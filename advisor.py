import json
import hashlib
import secrets
from getpass import getpass

#############
## cores classes

class Course:
    def __init__(self, course_id, name, prerequisites, major):
        self.course_id = course_id
        self.name = name
        self.prerequisites = prerequisites
        self.major = major

    def __str__(self):
        prereqs = ', '.join(self.prerequisites) if self.prerequisites else 'None'
        return f"{self.course_id}: {self.name} (Major: {self.major}, Prerequisites: {prereqs})"

class Student:
    def __init__(self, student_id, password_hash, salt, completed_courses, major):
        self.student_id = student_id
        self.password_hash = password_hash
        self.salt = salt
        self.completed_courses = completed_courses
        self.major = major

    def verify_password(self, password):
        return self.password_hash == hashlib.sha256((password + self.salt).encode()).hexdigest()

    def can_take_course(self, course):
        return (course.major == self.major and 
                all(prereq in self.completed_courses for prereq in course.prerequisites) and
                course.course_id not in self.completed_courses)

class Admin:
    def __init__(self, username, password_hash, salt):
        self.username = username
        self.password_hash = password_hash
        self.salt = salt

    def verify_password(self, password):
        return self.password_hash == hashlib.sha256((password + self.salt).encode()).hexdigest()
    

###############
### Course Advisor System
class CourseAdvisorSystem:
    def __init__(self):
        self.courses = []
        self.students = []
        self.admins = []
        self.load_data()

        if not self.admins:
            print("\nNo admin accounts found. Creating default admin...")
            self.create_admin("admin", "admin")

    def load_data(self):
        try:
            with open('database.json', 'r') as file:
                data = json.load(file)
                self.courses = [Course(c['course_id'], c['name'], c['prerequisites'], c['major']) 
                              for c in data.get('courses', [])]
                self.students = [Student(s['student_id'], s['password_hash'], s['salt'], 
                                       s['completed_courses'], s['major']) 
                               for s in data.get('students', [])]
                self.admins = [Admin(a['username'], a['password_hash'], a['salt']) 
                             for a in data.get('admins', [])]
        except (FileNotFoundError, json.JSONDecodeError):
            print("\nStarting with fresh database.")

    def save_data(self):
        data = {
            "courses": [{"course_id": c.course_id, "name": c.name, 
                        "prerequisites": c.prerequisites, "major": c.major} 
                       for c in self.courses],
            "students": [{"student_id": s.student_id, "password_hash": s.password_hash,
                         "salt": s.salt, "completed_courses": s.completed_courses,
                         "major": s.major} 
                        for s in self.students],
            "admins": [{"username": a.username, "password_hash": a.password_hash,
                       "salt": a.salt} 
                      for a in self.admins]
        }
        with open('database.json', 'w') as file:
            json.dump(data, file, indent=2)

    def login(self, username, password, user_type):
        if user_type == "student":
            for student in self.students:
                if student.student_id == username and student.verify_password(password):
                    return student
        elif user_type == "admin":
            for admin in self.admins:
                if admin.username == username and admin.verify_password(password):
                    return admin
        return None

    def create_student(self, student_id, password, major, completed_courses=None):
        if any(s.student_id == student_id for s in self.students):
            print("\nError: Student ID already exists.")
            return
        
        salt = secrets.token_hex(16)
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        
        self.students.append(Student(student_id, password_hash, salt, completed_courses or [], major))
        self.save_data()
        print(f"\nStudent {student_id} created successfully in {major} major.")

    def create_admin(self, username, password):
        if any(a.username == username for a in self.admins):
            print("\nError: Admin username already exists.")
            return
        
        salt = secrets.token_hex(16)
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        
        self.admins.append(Admin(username, password_hash, salt))
        self.save_data()
        print(f"\nAdmin {username} created successfully.")

    def add_course(self, course_id, name, prerequisites, major):
        if any(c.course_id == course_id for c in self.courses):
            print("\nError: Course ID already exists.")
            return
        
        self.courses.append(Course(course_id, name, prerequisites, major))
        self.save_data()
        print(f"\nCourse {course_id} added successfully to {major} major.")

    def delete_course(self):
        if not self.courses:
            print("\nNo courses available to delete.")
            return

        print("\nAvailable Courses:")
        for i, course in enumerate(self.courses, 1):
            print(f"{i}. {course}")

        try:
            selection = int(input("\nEnter course NUMBER to delete (0 to cancel): "))
            if selection == 0:
                return

            if 1 <= selection <= len(self.courses):
                course = self.courses[selection-1]
                
                blocking = []
                if any(course.course_id in s.completed_courses for s in self.students):
                    blocking.append("Students have completed this course")
                if any(course.course_id in c.prerequisites for c in self.courses if c.course_id != course.course_id):
                    blocking.append("Is prerequisite for other courses")
                
                if blocking:
                    print("\nCannot delete because:")
                    for issue in blocking:
                        print(f"- {issue}")
                    
                    if input("\nForce delete anyway? (y/n): ").lower() == 'y':
                        for student in self.students:
                            if course.course_id in student.completed_courses:
                                student.completed_courses.remove(course.course_id)
                        for other_course in self.courses:
                            if course.course_id in other_course.prerequisites:
                                other_course.prerequisites.remove(course.course_id)
                        
                        self.courses.remove(course)
                        self.save_data()
                        print(f"\nCourse {course.course_id} force deleted with cleanup.")
                else:
                    self.courses.remove(course)
                    self.save_data()
                    print(f"\nCourse {course.course_id} deleted successfully.")
        except ValueError:
            print("\nPlease enter a valid number!")

    def display_available_courses(self, major=None):
        courses = [c for c in self.courses if not major or c.major == major]
        if not courses:
            print("\nNo courses available.")
            return

        print(f"\nAvailable Courses ({major or 'All Majors'}):")
        for i, course in enumerate(courses, 1):
            print(f"{i}. {course}")

    def display_all_students(self):
        if not self.students:
            print("\nNo students registered.")
            return

        print("\nRegistered Students:")
        for i, student in enumerate(self.students, 1):
            print(f"{i}. {student.student_id} ({student.major}) - {len(student.completed_courses)} courses completed")

    def recommend_courses(self, student):
        """Recommends only courses that:
        - Match student's major
        - Have prerequisites fulfilled
        - Haven't been completed
        """
        return [c for c in self.courses if student.can_take_course(c)]

    def mark_course_completed(self, student, course_id):
        if course_id in student.completed_courses:
            print("\nCourse already marked as completed!")
            return False

        course = next((c for c in self.courses if c.course_id == course_id), None)
        if not course:
            print("\nInvalid course ID!")
            return False

        if course.major != student.major:
            print("\nCourse not available for your major!")
            return False

        missing_prereqs = [p for p in course.prerequisites if p not in student.completed_courses]
        if missing_prereqs:
            print("\nMissing prerequisites:")
            for p in missing_prereqs:
                print(f"- {p}")
            return False

        student.completed_courses.append(course_id)
        self.save_data()
        print(f"\nCourse {course_id} marked as completed!")
        return True



##########
### admin menu
def admin_menu(system, admin):
    while True:
        print("\nADMIN MENU")
        print("1. Create Course")
        print("2. View All Courses")
        print("3. Delete Course")
        print("4. Create Student")
        print("5. View All Students")
        print("6. Create Admin")
        print("7. Logout")

        choice = input("\nEnter choice (1-7): ").strip()

        if choice == "1":
            course_id = input("\nCourse ID (e.g., CS101): ").strip().upper()
            name = input("Course Name: ").strip()
            major = input("Major (CS/AI): ").strip().upper()

            if major not in ['CS', 'AI']:
                print("\nInvalid major. Must be CS or AI.")
                continue

            prerequisites = []
            while True:
                print(f"\nCurrent prerequisites: {prerequisites or 'None'}")
                system.display_available_courses()
                print("\n1. Add prerequisite")
                print("2. Remove prerequisite")
                print("3. Done")

                sub_choice = input("\nSelect option: ").strip()

                if sub_choice == "1":
                    try:
                        sel = int(input("Enter course NUMBER to add as prerequisite (0 to cancel): "))
                        if sel == 0:
                            continue
                        if 1 <= sel <= len(system.courses):
                            prereq = system.courses[sel-1].course_id
                            if prereq == course_id:
                                print("\nCourse cannot be prerequisite for itself!")
                            elif prereq in prerequisites:
                                print("\nAlready added!")
                            else:
                                prerequisites.append(prereq)
                        else:
                            print("\nInvalid selection!")
                    except ValueError:
                        print("\nPlease enter a number!")

                elif sub_choice == "2":
                    if not prerequisites:
                        print("\nNo prerequisites to remove!")
                        continue
                    
                    print("\nCurrent prerequisites:")
                    for i, p in enumerate(prerequisites, 1):
                        print(f"{i}. {p}")
                    
                    try:
                        sel = int(input("Enter NUMBER to remove (0 to cancel): "))
                        if sel == 0:
                            continue
                        if 1 <= sel <= len(prerequisites):
                            prerequisites.pop(sel-1)
                    except ValueError:
                        print("\nPlease enter a number!")

                elif sub_choice == "3":
                    break

                else:
                    print("\nInvalid option!")

            system.add_course(course_id, name, prerequisites, major)

        elif choice == "2":
            print("\nView Options:")
            print("1. All Courses")
            print("2. CS Courses")
            print("3. AI Courses")
            view_choice = input("\nSelect view option: ").strip()
            
            if view_choice == "1":
                system.display_available_courses()
            elif view_choice == "2":
                system.display_available_courses("CS")
            elif view_choice == "3":
                system.display_available_courses("AI")
            else:
                print("\nInvalid option!")

        elif choice == "3":
            system.delete_course()

        elif choice == "4":
            student_id = input("\nStudent ID: ").strip()
            password = getpass("Password: ")
            major = input("Major (CS/AI): ").strip().upper()

            if major not in ['CS', 'AI']:
                print("\nInvalid major. Must be CS or AI.")
                continue

            system.create_student(student_id, password, major)

        elif choice == "5":
            system.display_all_students()

        elif choice == "6":
            username = input("\nNew admin username: ").strip()
            password = getpass("Password: ")
            system.create_admin(username, password)

        elif choice == "7":
            break

        else:
            print("\nInvalid choice!")


########
## student menu
def student_menu(system, student):
    while True:
        print(f"\nSTUDENT MENU - {student.student_id} ({student.major})")
        print("1. View Recommended Courses")
        print("2. View Completed Courses")
        print("3. Mark Course Completed")
        print("4. View Degree Progress")
        print("5. Logout")

        choice = input("\nEnter choice (1-5): ").strip()

        if choice == "1":
            recommended = system.recommend_courses(student)
            if recommended:
                print(f"\nRecommended Courses ({len(recommended)} available):")
                for i, course in enumerate(recommended, 1):
                    print(f"{i}. {course}")
                    
                enroll = input("\nMark a course as completed? (y/n): ").lower()
                if enroll == 'y':
                    try:
                        sel = int(input("Enter course NUMBER to mark completed (0 to cancel): "))
                        if sel == 0:
                            continue
                        if 1 <= sel <= len(recommended):
                            course_id = recommended[sel-1].course_id
                            system.mark_course_completed(student, course_id)
                        else:
                            print("\nInvalid selection!")
                    except ValueError:
                        print("\nPlease enter a number!")
            else:
                print("\nNo recommended courses available. You may have completed all requirements!")

        elif choice == "2":
            if student.completed_courses:
                print("\nCompleted Courses:")
                for course_id in student.completed_courses:
                    course = next((c for c in system.courses if c.course_id == course_id), None)
                    print(f"- {course_id}: {course.name if course else 'Unknown Course'}")
            else:
                print("\nNo courses completed yet.")

        elif choice == "3":
            major_courses = [c for c in system.courses if c.major == student.major and c.course_id not in student.completed_courses]
            if not major_courses:
                print("\nNo available courses to mark as completed!")
                continue
                
            print("\nAvailable Courses:")
            for i, course in enumerate(major_courses, 1):
                print(f"{i}. {course.course_id}: {course.name}")
                
            try:
                selection = input("\nEnter course NUMBER to mark completed (or 'cancel'): ").strip()
                if selection.lower() == 'cancel':
                    continue
                    
                selection = int(selection)
                if 1 <= selection <= len(major_courses):
                    course_id = major_courses[selection-1].course_id
                    system.mark_course_completed(student, course_id)
                else:
                    print("\nInvalid selection!")
            except ValueError:
                print("\nPlease enter a valid number!")

        elif choice == "4":
            major_courses = [c for c in system.courses if c.major == student.major]
            completed = len([cid for cid in student.completed_courses if cid in [c.course_id for c in major_courses]])
            total = len(major_courses)
            print(f"\nDegree Progress: {completed}/{total} courses ({completed/total*100:.1f}%)")

        elif choice == "5":
            break
        else:
            print("\nInvalid choice!")


########
## Main function

def main():
    print("\n" + "="*50)
    print("Welcome to the Yeshiva University Course Advisor")
    print("="*50)
    print("A comprehensive system for managing:")
    print("- MS Computer Science program")
    print("- MS Artificial Intelligence program")
    print("="*50)
    
    system = CourseAdvisorSystem()

    while True:
        print("\nMain Menu:")
        print("1. Student Login")
        print("2. Admin Login")
        print("3. Exit")

        choice = input("\nEnter choice: ").strip()

        if choice == "1":
            student_id = input("\nStudent ID: ").strip()
            password = getpass("Password: ")
            student = system.login(student_id, password, "student")
            if student:
                print(f"\nWelcome, {student.student_id}!")
                student_menu(system, student)
            else:
                print("\nInvalid credentials.")

        elif choice == "2":
            username = input("\nUsername: ").strip()
            password = getpass("Password: ")
            admin = system.login(username, password, "admin")
            if admin:
                print(f"\nWelcome, {admin.username}!")
                admin_menu(system, admin)
            else:
                print("\nInvalid credentials.")

        elif choice == "3":
            print("\nThank you for using the Course Advisor System. Goodbye!")
            break

        else:
            print("\nInvalid choice. Please try again.")

if __name__ == "__main__":
    main()
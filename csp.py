import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import random
from itertools import product
import io

# CSP Solver Class
class TimetableCSP:
    def __init__(self, courses, instructors, rooms, time_slots, sections):
        self.courses = courses
        self.instructors = instructors
        self.rooms = rooms
        self.time_slots = time_slots
        self.sections = sections
        self.assignment = {}
        self.variables = self._create_variables()
        self.domains = self._create_domains()
        
    def _create_variables(self):
        """Create variables: each lecture that needs to be scheduled"""
        variables = []
        for _, section in self.sections.iterrows():
            for _, course in self.courses.iterrows():
                # Each course needs lectures per week based on credits
                lectures_needed = course['Credits']
                for lec_num in range(lectures_needed):
                    var_name = f"{course['CourseID']}_S{section['SectionID']}_L{lec_num}"
                    variables.append({
                        'name': var_name,
                        'course': course['CourseID'],
                        'section': section['SectionID'],
                        'type': course['Type'],
                        'lecture_num': lec_num
                    })
        return variables
    
    def _create_domains(self):
        """Create domains for each variable: (time_slot, room, instructor)"""
        domains = {}
        for var in self.variables:
            course = self.courses[self.courses['CourseID'] == var['course']].iloc[0]
            
            # Find qualified instructors
            qualified_instructors = [
                inst for _, inst in self.instructors.iterrows()
                if var['course'] in inst['QualifiedCourses'].split(',')
            ]
            
            # Find suitable rooms
            suitable_rooms = [
                room for _, room in self.rooms.iterrows()
                if room['Type'] == var['type']
            ]
            
            # Generate all possible assignments
            domain = []
            for slot in self.time_slots:
                for room in suitable_rooms:
                    for instructor in qualified_instructors:
                        domain.append({
                            'time_slot': slot,
                            'room': room['RoomID'],
                            'instructor': instructor['InstructorID'],
                            'day': slot['Day'],
                            'start': slot['StartTime']
                        })
            
            domains[var['name']] = domain
        return domains
    
    def check_hard_constraints(self, var_name, assignment_value):
        """Check if assignment violates hard constraints"""
        # Check against already assigned variables
        for assigned_var, assigned_val in self.assignment.items():
            # 1. No professor teaches two classes at same time
            if (assigned_val['instructor'] == assignment_value['instructor'] and
                assigned_val['day'] == assignment_value['day'] and
                assigned_val['start'] == assignment_value['start']):
                return False
            
            # 2. No room hosts two classes at same time
            if (assigned_val['room'] == assignment_value['room'] and
                assigned_val['day'] == assignment_value['day'] and
                assigned_val['start'] == assignment_value['start']):
                return False
        
        return True
    
    def solve(self, max_attempts=1000):
        """Backtracking search with randomization"""
        attempt = 0
        while attempt < max_attempts:
            self.assignment = {}
            if self._backtrack():
                return True
            attempt += 1
        return False
    
    def _backtrack(self):
        """Recursive backtracking"""
        if len(self.assignment) == len(self.variables):
            return True
        
        # Select unassigned variable
        var = None
        for v in self.variables:
            if v['name'] not in self.assignment:
                var = v
                break
        
        if var is None:
            return True
        
        # Try values from domain (shuffled for randomization)
        domain = self.domains[var['name']].copy()
        random.shuffle(domain)
        
        for value in domain:
            if self.check_hard_constraints(var['name'], value):
                self.assignment[var['name']] = value
                
                if self._backtrack():
                    return True
                
                del self.assignment[var['name']]
        
        return False
    
    def get_timetable_df(self):
        """Convert assignment to readable DataFrame"""
        if not self.assignment:
            return None
        
        data = []
        for var_name, assignment in self.assignment.items():
            var = next(v for v in self.variables if v['name'] == var_name)
            course_info = self.courses[self.courses['CourseID'] == var['course']].iloc[0]
            
            data.append({
                'Course': course_info['CourseName'],
                'CourseID': var['course'],
                'Section': var['section'],
                'Type': var['type'],
                'Day': assignment['day'],
                'Time': assignment['start'],
                'Room': assignment['room'],
                'Instructor': assignment['instructor']
            })
        
        df = pd.DataFrame(data)
        df = df.sort_values(['Section', 'Day', 'Time'])
        return df


# Streamlit UI
st.set_page_config(page_title="Timetable Generator", layout="wide")
st.title("🎓 Automated Timetable Generator")
st.markdown("### Constraint Satisfaction Problem (CSP) Solver")

# Sidebar for data input
with st.sidebar:
    st.header("📊 Data Input")
    input_method = st.radio("Choose input method:", ["Use Sample Data", "Upload Excel"])

# Initialize data
if input_method == "Use Sample Data":
    # Sample data
    courses_data = {
        'CourseID': ['CS101', 'CS102', 'CS201', 'CS202', 'CS301'],
        'CourseName': ['Programming I', 'Data Structures', 'Algorithms', 'Database', 'AI'],
        'Credits': [3, 3, 3, 3, 2],
        'Type': ['Lab', 'Lab', 'Lecture', 'Lab', 'Lecture']
    }
    
    instructors_data = {
        'InstructorID': ['Dr_Ahmed', 'Dr_Sara', 'Dr_Mohamed'],
        'Name': ['Dr. Ahmed Ali', 'Dr. Sara Hassan', 'Dr. Mohamed Kamal'],
        'QualifiedCourses': ['CS101,CS102', 'CS201,CS301', 'CS202,CS301']
    }
    
    rooms_data = {
        'RoomID': ['Lab1', 'Lab2', 'Room101', 'Room102'],
        'Type': ['Lab', 'Lab', 'Lecture', 'Lecture'],
        'Capacity': [30, 30, 50, 50]
    }
    
    time_slots_data = {
        'Day': ['Sunday', 'Sunday', 'Monday', 'Monday', 'Tuesday', 'Tuesday'],
        'StartTime': ['9:00', '10:45', '9:00', '10:45', '9:00', '10:45'],
        'EndTime': ['10:30', '12:15', '10:30', '12:15', '10:30', '12:15']
    }
    
    sections_data = {
        'SectionID': [1, 2],
        'Semester': [1, 1],
        'StudentCount': [25, 28]
    }
    
    courses_df = pd.DataFrame(courses_data)
    instructors_df = pd.DataFrame(instructors_data)
    rooms_df = pd.DataFrame(rooms_data)
    time_slots_df = pd.DataFrame(time_slots_data)
    sections_df = pd.DataFrame(sections_data)

else:
    st.sidebar.write("ارفع الخمس ملفات Excel التالية:")
    courses_file = st.sidebar.file_uploader("📘 Courses file", type=['xlsx'], key="courses")
    instructors_file = st.sidebar.file_uploader("👨‍🏫 Instructors file", type=['xlsx'], key="instructors")
    rooms_file = st.sidebar.file_uploader("🏫 Rooms file", type=['xlsx'], key="rooms")
    timeslots_file = st.sidebar.file_uploader("🕒 TimeSlots file", type=['xlsx'], key="timeslots")
    sections_file = st.sidebar.file_uploader("👥 Sections file", type=['xlsx'], key="sections")

    if all([courses_file, instructors_file, rooms_file, timeslots_file, sections_file]):
        courses_df = pd.read_excel(courses_file)
        instructors_df = pd.read_excel(instructors_file)
        rooms_df = pd.read_excel(rooms_file)
        time_slots_df = pd.read_excel(timeslots_file)
        sections_df = pd.read_excel(sections_file)
    else:
        st.warning("⬆️ من فضلك ارفع كل الملفات الخمسة أولًا.")
        st.stop()
        
# Display input data
with st.expander("📚 View Input Data"):
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Courses")
        st.dataframe(courses_df, use_container_width=True)
        st.subheader("Rooms")
        st.dataframe(rooms_df, use_container_width=True)
    with col2:
        st.subheader("Instructors")
        st.dataframe(instructors_df, use_container_width=True)
        st.subheader("Time Slots")
        st.dataframe(time_slots_df, use_container_width=True)
    st.subheader("Sections")
    st.dataframe(sections_df, use_container_width=True)

# Generate button
if st.button("🚀 Generate Timetable", type="primary", use_container_width=True):
    with st.spinner("Solving CSP... This may take a moment..."):
        start_time = datetime.now()
        
        # Convert time_slots_df to list of dicts
        time_slots_list = time_slots_df.to_dict('records')
        
        # Create CSP solver
        csp = TimetableCSP(courses_df, instructors_df, rooms_df, time_slots_list, sections_df)
        
        # Solve
        success = csp.solve(max_attempts=500)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
    
    if success:
        st.success(f"✅ Timetable generated successfully in {duration:.2f} seconds!")
        
        # Get timetable
        timetable_df = csp.get_timetable_df()
        
        # Display statistics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Classes", len(timetable_df))
        with col2:
            st.metric("Sections", len(sections_df))
        with col3:
            st.metric("Courses", len(courses_df))
        with col4:
            st.metric("Generation Time", f"{duration:.2f}s")
        
        # Display timetable
        st.subheader("📅 Generated Timetable")
        
        # Filter by section
        section_filter = st.selectbox("Filter by Section:",  ['All'] + list(timetable_df['Section'].unique()))
        
        if section_filter != 'All':
            display_df = timetable_df[timetable_df['Section'] == section_filter]
        else:
            display_df = timetable_df
        
        st.dataframe(display_df, use_container_width=True)
        
        # Download option
        excel_buffer = io.BytesIO()
        with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
            timetable_df.to_excel(writer, sheet_name='Timetable', index=False)
        
        st.download_button(
            label="📥 Download Timetable (Excel)",
            data=excel_buffer.getvalue(),
            file_name="timetable_generated.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        
        # Show constraint satisfaction summary
        st.subheader("✓ Constraint Verification")
        st.success("✅ All hard constraints satisfied!")
        st.info("""
        **Hard Constraints Checked:**
        - No professor teaches multiple classes simultaneously
        - No room hosts multiple classes simultaneously  
        - All required lectures scheduled
        - Room types match course types (Lab/Lecture)
        """)
        
    else:
        st.error("❌ Could not find valid timetable. Try adjusting constraints or adding more resources.")

# Instructions
with st.expander("ℹ️ How to Use"):
    st.markdown("""
    ### Instructions:
    1. **Use Sample Data** - Start with built-in example data
    2. **Upload Excel** - Upload your own data with sheets: Courses, Instructors, Rooms, TimeSlots, Sections
    3. Click **Generate Timetable** to solve the CSP
    4. Download the result as Excel file
    
    ### Excel Format:
    - **Courses**: CourseID, CourseName, Credits, Type
    - **Instructors**: InstructorID, Name, QualifiedCourses (comma-separated)
    - **Rooms**: RoomID, Type, Capacity
    - **TimeSlots**: Day, StartTime, EndTime
    - **Sections**: SectionID, Semester, StudentCount
    """)

st.markdown("---")
st.caption("CSIT Department - Intelligent Systems Project Fall 2025/2026")
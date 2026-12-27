import streamlit as st
import mysql.connector
import pandas as pd

# ================= DATABASE CONNECTION =================

st.set_page_config(
    page_title="CareerPath AI",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 CareerPath AI")
st.sidebar.title("Navigation")

db_password = st.sidebar.text_input(
    "MySQL Password",
    type="password"
)

def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=db_password,
        database="careerpath_ai"
    )

def run_query(query, params=None):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute(query, params or ())
    result = cursor.fetchall()
    cursor.close()
    connection.close()
    return pd.DataFrame(result)

def execute_query(query, params=None):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(query, params or ())
    connection.commit()
    cursor.close()
    connection.close()

# ================= NAVIGATION =================

pages = [
    "Home",
    "Student Profile",
    "Skill Assessment",
    "Career Analysis",
    "Learning Roadmap",
    "Student Performance",
    "Admin Dashboard",
    "Learning Progress"
]

page = st.sidebar.radio("Select Page", pages)

# ================= HOME =================

if page == "Home":
    st.header("Welcome to CareerPath AI")
    st.write(
        "AI-based Student Skill Analysis and Career Recommendation System"
    )

    st.info(
        "Identify your skills, analyze career opportunities "
        "and improve your learning progress."
    )

# ================= STUDENT PROFILE =================

elif page == "Student Profile":
    st.header("Student Profile")

    name = st.text_input("Student Name")
    department = st.selectbox(
        "Department",
        ["CSE", "IT", "AI & DS", "ECE", "EEE", "Mechanical", "Civil"],
        key="profile_department"
    )
    graduation_year = st.number_input(
        "Graduation Year",
        min_value=2024,
        max_value=2035,
        value=2028
    )

    if st.button("Submit Profile"):
        if name.strip():
            try:
                execute_query(
                    """
                    INSERT INTO students
                    (student_name, department, graduation_year)
                    VALUES (%s, %s, %s)
                    """,
                    (name, department, graduation_year)
                )
                st.success("Student Profile has been submitted!")
            except Exception as e:
                st.error(f"Database Error: {e}")
        else:
            st.warning("Enter student name.")

# ================= SKILL ASSESSMENT =================

elif page == "Skill Assessment":
    st.header("Skill Assessment")

    try:
        department = st.selectbox(
            "Select Department",
            ["CSE", "IT", "AI & DS", "ECE", "EEE", "Mechanical", "Civil"],
            key="assessment_department"
        )

        skills = run_query(
            """
            SELECT s.skill_id, s.skill_name
            FROM skills s
            INNER JOIN skill_department sd
            ON s.skill_id = sd.skill_id
            WHERE sd.department = %s
            ORDER BY s.skill_name
            """,
            (department,)
        )

        if not skills.empty:
            student_id = st.number_input(
                "Student ID",
                min_value=1,
                step=1
            )

            selected_skills = st.multiselect(
                "Select Your Skills",
                skills["skill_name"].tolist()
            )

            if st.button("Save Skills"):
                for skill in selected_skills:
                    skill_id = int(
                        skills.loc[
                            skills["skill_name"] == skill,
                            "skill_id"
                        ].iloc[0]
                    )

                    execute_query(
                        """
                        INSERT INTO student_skills
                        (student_id, skill_id, proficiency_level)
                        VALUES (%s, %s, %s)
                        """,
                        (student_id, skill_id, "Beginner")
                    )

                st.success("Skills saved successfully!")
        else:
            st.warning("No skills found for this department.")

    except Exception as e:
        st.error(f"Skill Assessment Error: {e}")

# ================= CAREER ANALYSIS =================

elif page == "Career Analysis":
    st.header("Career Analysis")

    try:
        students = run_query(
            """
            SELECT student_id, student_name
            FROM students
            ORDER BY student_id
            """
        )

        if not students.empty:
            student_names = students["student_name"].tolist()

            selected_student = st.selectbox(
                "Select Student",
                student_names
            )

            student_id = int(
                students.loc[
                    students["student_name"] == selected_student,
                    "student_id"
                ].iloc[0]
            )

            result = run_query(
                """
                SELECT
                    jr.role_name,
                    COUNT(DISTINCT rrs.skill_id) AS total_required_skills,
                    COUNT(DISTINCT ss.skill_id) AS matched_skills,
                    ROUND(
                        COUNT(DISTINCT ss.skill_id) * 100.0 /
                        NULLIF(COUNT(DISTINCT rrs.skill_id), 0),
                        2
                    ) AS match_percentage
                FROM students st
                JOIN role_department rd
                    ON rd.department = st.department
                JOIN job_roles jr
                    ON jr.role_id = rd.role_id
                LEFT JOIN role_required_skills rrs
                    ON rrs.role_id = jr.role_id
                LEFT JOIN student_skills ss
                    ON ss.student_id = st.student_id
                    AND ss.skill_id = rrs.skill_id
                WHERE st.student_id = %s
                GROUP BY jr.role_id, jr.role_name
                ORDER BY match_percentage DESC
                """,
                (student_id,)
            )

            st.subheader("Career Role Matching")

            if not result.empty:
                st.dataframe(result, use_container_width=True)

                best_role = result.iloc[0]

                st.success(
                    f"Best Matching Role: {best_role['role_name']}"
                )
                st.metric(
                    "Skill Match",
                    f"{best_role['match_percentage']}%"
                )
            else:
                st.warning("No career matching data found.")
        else:
            st.warning("Please create a student profile first.")

    except Exception as e:
        st.error(f"Career Analysis Error: {e}")

# ================= LEARNING ROADMAP =================

elif page == "Learning Roadmap":
    st.header("Learning Roadmap")

    try:
        students = run_query(
            """
            SELECT student_id, student_name
            FROM students
            ORDER BY student_id
            """
        )

        if not students.empty:
            selected_student = st.selectbox(
                "Select Student",
                students["student_name"].tolist(),
                key="roadmap_student"
            )

            student_id = int(
                students.loc[
                    students["student_name"] == selected_student,
                    "student_id"
                ].iloc[0]
            )

            resources = run_query(
                """
                SELECT DISTINCT
                    s.skill_name,
                    lr.resource_title,
                    lr.resource_type,
                    lr.resource_url
                FROM student_skills ss
                JOIN skills s ON s.skill_id = ss.skill_id
                JOIN learning_resources lr
                    ON lr.skill_id = s.skill_id
                WHERE ss.student_id = %s
                ORDER BY s.skill_name
                """,
                (student_id,)
            )

            if not resources.empty:
                st.subheader("Learning Resources")
                st.dataframe(resources, use_container_width=True)
            else:
                st.info("No learning resources available.")
        else:
            st.warning("No student profiles found.")

    except Exception as e:
        st.error(f"Learning Roadmap Error: {e}")

# ================= STUDENT PERFORMANCE =================

elif page == "Student Performance":
    st.header("Student Performance")

    try:
        performance = run_query(
            """
            SELECT
                st.student_name,
                st.department,
                COUNT(DISTINCT ss.skill_id) AS total_skills
            FROM students st
            LEFT JOIN student_skills ss
                ON ss.student_id = st.student_id
            GROUP BY st.student_id, st.student_name, st.department
            ORDER BY total_skills DESC
            """
        )

        st.dataframe(performance, use_container_width=True)

        if not performance.empty:
            st.bar_chart(
                performance.set_index("student_name")["total_skills"]
            )

    except Exception as e:
        st.error(f"Student Performance Error: {e}")

# ================= ADMIN DASHBOARD =================

elif page == "Admin Dashboard":
    st.header("Admin Dashboard")

    try:
        students = run_query(
            "SELECT COUNT(*) AS total FROM students"
        )
        skills = run_query(
            "SELECT COUNT(*) AS total FROM skills"
        )
        roles = run_query(
            "SELECT COUNT(*) AS total FROM job_roles"
        )
        resources = run_query(
            "SELECT COUNT(*) AS total FROM learning_resources"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Total Students", int(students.iloc[0]["total"]))
        c2.metric("Total Skills", int(skills.iloc[0]["total"]))
        c3.metric("Total Job Roles", int(roles.iloc[0]["total"]))
        c4.metric("Learning Resources", int(resources.iloc[0]["total"]))

        st.subheader("Student Details")

        student_data = run_query(
            """
            SELECT student_id, student_name, department, graduation_year
            FROM students
            ORDER BY student_id
            """
        )

        st.dataframe(student_data, use_container_width=True)

        st.subheader("Department Role Mapping")

        mapping = run_query(
            """
            SELECT department, COUNT(DISTINCT role_id) AS total_roles
            FROM role_department
            GROUP BY department
            ORDER BY department
            """
        )

        st.dataframe(mapping, use_container_width=True)

    except Exception as e:
        st.error(f"Admin Dashboard Error: {e}")

# ================= LEARNING PROGRESS =================

elif page == "Learning Progress":
    st.header("Learning Progress")

    try:
        students = run_query(
            """
            SELECT student_id, student_name
            FROM students
            ORDER BY student_id
            """
        )

        if not students.empty:
            selected_student = st.selectbox(
                "Select Student",
                students["student_name"].tolist(),
                key="progress_student"
            )

            student_id = int(
                students.loc[
                    students["student_name"] == selected_student,
                    "student_id"
                ].iloc[0]
            )

            progress = run_query(
                """
                SELECT
                    s.skill_name,
                    slp.is_completed,
                    slp.completed_at
                FROM student_learning_progress slp
                LEFT JOIN skills s
                    ON s.skill_id = slp.skill_id
                WHERE slp.student_id = %s
                ORDER BY s.skill_name
                """,
                (student_id,)
            )

            if not progress.empty:
                st.dataframe(progress, use_container_width=True)

                completed = int(
                    (progress["is_completed"] == 1).sum()
                )
                total = len(progress)

                st.metric("Completed Skills", completed)
                st.metric("Total Progress Items", total)

                st.progress(completed / total if total else 0)
            else:r
                st.info("No learning progress records found.")
        else:
            st.warning("No student profiles found.")

    except Exception as e:
        st.error(f"Learning Progress Error: {e}")
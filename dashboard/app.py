import streamlit as st
import mysql.connector
import pandas as pd
import hashlib
import secrets
import hmac
from pathlib import Path
# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="CareerPath AI",
    page_icon="🎓",
    layout="wide"
)
st.markdown("""
<style>

.stApp {
    background: #f4f7fc;
    color: #172b4d;
}

[data-testid="stSidebar"] {
    background: #102b4e;
}

[data-testid="stSidebar"] label {
    color: white !important;
}

[data-testid="stSidebar"] input {
    color: #172b4d !important;
    background-color: white !important;
}


.main-title {
    font-size: 42px;
    font-weight: 800;
    color: #17365d;
    letter-spacing: -1px;
}

.sub-title {
    font-size: 17px;
    color: #667b96;
}

h1, h2, h3 {
    color: #17365d !important;
    font-weight: 700 !important;
}

div.stButton > button {
    background: #244f85;
    color: white;
    border: none;
    border-radius: 10px;
    padding: 10px 22px;
    font-weight: 600;
    transition: 0.2s;
}

div.stButton > button:hover {
    background: #102b4e;
    color: white;
    transform: translateY(-2px);
}

div[data-testid="stMetric"] {
    background: white;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #e1e8f0;
    box-shadow: 0 3px 12px rgba(20, 45, 78, 0.06);
}

div[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
}

input, textarea {
    border-radius: 8px !important;
}

hr {
    border-color: #dce5f0;
}
[data-testid="stSidebar"] h2 {
    color: #FFFFFF !important;
    font-size: 25px !important;
    font-weight: 800 !important;
    text-shadow: 0 1px 3px rgba(0,0,0,0.4);
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# DATABASE CONNECTION
# =====================================================

st.sidebar.header("🔌 Database Connection")

db_password = st.sidebar.text_input(
    "MySQL Password",
    type="password"
)


def get_connection():
    return mysql.connector.connect(
        host=st.secrets["mysql"]["host"],
        port=int(st.secrets["mysql"]["port"]),
        user=st.secrets["mysql"]["user"],
        password=st.secrets["mysql"]["password"],
        database=st.secrets["mysql"]["database"],
        ssl_verify_cert=False
    )


def run_query(query, params=()):

    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params)

        result = cursor.fetchall()

        return pd.DataFrame(result)

    finally:
        cursor.close()
        connection.close()


def execute_query(query, params=()):

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute(query, params)
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


# =====================================================
# PASSWORD SECURITY
# =====================================================

def hash_password(password):

    salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        600000
    ).hex()

    return salt + "$" + hashed


def verify_password(password, stored_hash):

    try:
        salt, original_hash = stored_hash.split("$")

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            600000
        ).hex()

        return hmac.compare_digest(
            new_hash,
            original_hash
        )

    except Exception:
        return False


# =====================================================
# SESSION STATE
# =====================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "student_id" not in st.session_state:
    st.session_state.student_id = None

if "student_name" not in st.session_state:
    st.session_state.student_name = ""


# =====================================================
# LOGIN AND REGISTRATION
# =====================================================

if not st.session_state.logged_in:

    if not db_password:

        st.info("Enter your MySQL password in the sidebar.")

        st.stop()

    login_tab, register_tab = st.tabs(
        ["Login", "Register"]
    )

    with login_tab:

        st.subheader("Student Login")

        login_email = st.text_input(
            "Email",
            key="login_email"
        )

        login_password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login", key="login_button"):

            try:

                user = run_query(
                    """
                    SELECT
                        s.student_id,
                        s.student_name,
                        sa.password_hash
                    FROM students s
                    INNER JOIN student_accounts sa
                        ON s.student_id = sa.student_id
                    WHERE s.email = %s
                    """,
                    (login_email,)
                )

                if user.empty:

                    st.error("Account not found.")

                elif verify_password(
                    login_password,
                    user.iloc[0]["password_hash"]
                ):

                    st.session_state.logged_in = True

                    st.session_state.student_id = int(
                        user.iloc[0]["student_id"]
                    )

                    st.session_state.student_name = (
                        user.iloc[0]["student_name"]
                    )

                    st.success("Login successful!")

                    st.rerun()

                else:

                    st.error("Incorrect password.")

            except Exception as e:

                st.error(f"Login Error: {e}")


    with register_tab:

        st.subheader("Create Student Account")

        reg_name = st.text_input(
            "Student Name",
            key="reg_name"
        )

        reg_email = st.text_input(
            "Email Address",
            key="reg_email"
        )

        reg_department = st.selectbox(
            "Department",
            [
                "CSE",
                "IT",
                "AI & DS",
                "ECE",
                "EEE",
                "Civil",
                "Mechanical",
                "Other"
            ],
            key="reg_department"
        )

        reg_year = st.number_input(
            "Graduation Year",
            min_value=2026,
            max_value=2040,
            value=2028,
            key="reg_year"
        )

        reg_password = st.text_input(
            "Create Password",
            type="password",
            key="reg_password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password"
        )

        if st.button("Register", key="register_button"):

            email = reg_email.strip().lower()
            name = reg_name.strip()

            if not all([
                name,
                email,
                reg_password,
                confirm_password
            ]):
                st.warning("Please fill all fields.")

            elif "@" not in email:
                st.warning("Enter a valid email address.")

            elif len(reg_password) < 8:
                st.warning(
                    "Password must contain at least 8 characters."
                )

            elif reg_password != confirm_password:
                st.warning("Passwords do not match.")

            else:

                connection = None
                cursor = None

                try:

                    connection = get_connection()
                    cursor = connection.cursor()

                    # Check existing student by email
                    cursor.execute(
                        """
                        SELECT student_id
                        FROM students
                        WHERE LOWER(email) = %s
                        """,
                        (email,)
                    )

                    existing_students = cursor.fetchall()

                    if len(existing_students) > 1:

                        st.error(
                            "Duplicate student records found. "
                            "Please contact the administrator."
                        )

                    else:

                        if len(existing_students) == 1:

                            student_id = existing_students[0][0]

                            # Check existing login account
                            cursor.execute(
                                """
                                SELECT account_id
                                FROM student_accounts
                                WHERE student_id = %s
                                """,
                                (student_id,)
                            )

                            existing_account = cursor.fetchone()

                            if existing_account:
                                st.error(
                                    "This student already has an account. "
                                    "Please Login."
                                )

                            else:

                                password_hash = hash_password(
                                    reg_password
                                )

                                cursor.execute(
                                    """
                                    INSERT INTO student_accounts
                                    (student_id, password_hash)
                                    VALUES (%s, %s)
                                    """,
                                    (student_id, password_hash)
                                )

                                connection.commit()

                                st.success(
                                    "Account created successfully! "
                                    "Please Login."
                                )

                        else:

                            # Prevent duplicate student name
                            cursor.execute(
                                """
                                SELECT student_id
                                FROM students
                                WHERE LOWER(TRIM(student_name)) = %s
                                AND department = %s
                                AND graduation_year = %s
                                """,
                                (
                                    name.lower(),
                                    reg_department,
                                    int(reg_year)
                                )
                            )

                            duplicate_student = cursor.fetchone()

                            if duplicate_student:

                                st.error(
                                    "Student record already exists "
                                    "with another email. "
                                    "Please contact the administrator."
                                )

                            else:

                                cursor.execute(
                                    """
                                    INSERT INTO students
                                    (
                                        student_name,
                                        email,
                                        department,
                                        graduation_year
                                    )
                                    VALUES (%s, %s, %s, %s)
                                    """,
                                    (
                                        name,
                                        email,
                                        reg_department,
                                        int(reg_year)
                                    )
                                )

                                new_student_id = cursor.lastrowid

                                password_hash = hash_password(
                                    reg_password
                                )

                                cursor.execute(
                                    """
                                    INSERT INTO student_accounts
                                    (student_id, password_hash)
                                    VALUES (%s, %s)
                                    """,
                                    (
                                        new_student_id,
                                        password_hash
                                    )
                                )

                                connection.commit()

                                st.success(
                                    "Registration successful! "
                                    "Please login."
                                )

                except mysql.connector.Error as e:

                    if connection:
                        connection.rollback()

                    st.error(f"Registration Error: {e}")

                finally:

                    if cursor:
                        cursor.close()

                    if connection:
                        connection.close()


# =====================================================
# NAVIGATION
# =====================================================

st.sidebar.divider()

st.sidebar.success(
    f"Welcome, {st.session_state.student_name}"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "Student Profile",
        "Skill Assessment",
        "Career Analysis",
        "Learning Roadmap",
        "Student Performance",
        "Learning Progress",
        "Admin Dashboard"
    ],
    key="main_navigation"
)

if st.sidebar.button("Logout"):

    st.session_state.logged_in = False
    st.session_state.student_id = None
    st.session_state.student_name = ""

    st.rerun()


student_id = st.session_state.student_id


# =====================================================
# HOME
# =====================================================

# =====================================================
# HOME DASHBOARD
# =====================================================

if page == "Home" and st.session_state.logged_in:

    st.title("🎓 Welcome to CareerPath AI")

    st.write(
        "Your personalized student career guidance dashboard."
    )
  
# =====================================
# ANALYTICS CHARTS
# =====================================
 
    st.header("📈 Your Learning Analytics")

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.write("🧠 Skill Proficiency Analysis")


        skill_chart = run_query(
            """
            SELECT proficiency_level, COUNT(*) AS skill_count
            FROM student_skills
            WHERE student_id = %s
            GROUP BY proficiency_level
            """,
            (student_id,)
        )

        if not skill_chart.empty:
            skill_chart = skill_chart.set_index("proficiency_level")
            st.bar_chart(skill_chart["skill_count"])
        else:
            st.info("No skill data available yet.")

    with chart_col2:
        st.write("📚 Learning Progress")

        learning_chart = run_query(
            """
            SELECT
                CASE
                    WHEN is_completed = 1 THEN 'Completed'
                    ELSE 'Pending'
                END AS status,
                COUNT(*) AS total
            FROM student_learning_progress
            WHERE student_id = %s
            GROUP BY status
            """,
            (student_id,)
        )

        if not learning_chart.empty:
            learning_chart = learning_chart.set_index("status")
            st.bar_chart(learning_chart["total"])
        else:
            st.info("No learning progress available yet.")


# =====================================================
# SKILL ASSESSMENT
# =====================================================

elif page == "Skill Assessment":

    st.header("🧠 Skill Assessment")

    profile = run_query(
        """
        SELECT department
        FROM students
        WHERE student_id = %s
        """,
        (student_id,)
    )

    if profile.empty:

        st.warning("Student profile not found.")

    else:

        department = profile.iloc[0]["department"]

        st.info(f"Your Department: {department}")

        skills = run_query(
            """
            SELECT DISTINCT
                s.skill_id,
                s.skill_name
            FROM skills s
            INNER JOIN skill_department sd
                ON s.skill_id = sd.skill_id
            WHERE sd.department = %s
            ORDER BY s.skill_name
            """,
            (department,)
        )

        if skills.empty:

            st.warning("No skills available for this department.")

        else:

            skill_options = {
                row["skill_name"]: int(row["skill_id"])
                for _, row in skills.iterrows()
            }

            selected_skills = st.multiselect(
                "Select Your Skills",
                list(skill_options.keys()),
                key="assessment_skills"
            )

            proficiency = st.selectbox(
                "Proficiency Level",
                ["Beginner", "Intermediate", "Advanced"],
                key="assessment_proficiency"
            )

            experience = st.number_input(
                "Years of Experience",
                min_value=0.0,
                max_value=99.0,
                value=0.0,
                step=0.5,
                key="assessment_experience"
            )

            if st.button("Save Skills"):

                if not selected_skills:

                    st.warning("Select at least one skill.")

                else:

                    for skill_name in selected_skills:

                        selected_id = skill_options[skill_name]

                        existing = run_query(
                            """
                            SELECT student_skill_id
                            FROM student_skills
                            WHERE student_id = %s
                              AND skill_id = %s
                            """,
                            (student_id, selected_id)
                        )

                        if existing.empty:

                            execute_query(
                                """
                                INSERT INTO student_skills
                                (
                                    student_id,
                                    skill_id,
                                    proficiency_level,
                                    years_experience
                                )
                                VALUES (%s, %s, %s, %s)
                                """,
                                (
                                    student_id,
                                    selected_id,
                                    proficiency,
                                    experience
                                )
                            )

                        else:

                            execute_query(
                                """
                                UPDATE student_skills
                                SET
                                    proficiency_level = %s,
                                    years_experience = %s
                                WHERE student_id = %s
                                  AND skill_id = %s
                                """,
                                (
                                    proficiency,
                                    experience,
                                    student_id,
                                    selected_id
                                )
                            )

                    st.session_state["success_message"]="Skills saved successfully!"

                    st.rerun()


# =====================================================
# CAREER ANALYSIS
# =====================================================

elif page == "Career Analysis":

    st.header("🎯 Career Analysis")

    profile = run_query(
        """
        SELECT department
        FROM students
        WHERE student_id = %s
        """,
        (student_id,)
    )

    if not profile.empty:

        department = profile.iloc[0]["department"]

        roles = run_query(
            """
            SELECT
                jr.role_id,
                jr.role_name,
                jr.role_description
            FROM job_roles jr
            INNER JOIN role_department rd
                ON jr.role_id = rd.role_id
            WHERE rd.department = %s
            ORDER BY jr.role_name
            """,
            (department,)
        )

        if roles.empty:

            st.warning("No career roles found for your department.")

        else:

            role_names = roles["role_name"].tolist()

            selected_role = st.selectbox(
                "Choose Career Role",
                role_names
            )

            role_id = int(
                roles.loc[
                    roles["role_name"] == selected_role,
                    "role_id"
                ].iloc[0]
            )

            required = run_query(
                """
                SELECT
                    s.skill_id,
                    s.skill_name,
                    rrs.importance,
                    rrs.required_level
                FROM role_required_skills rrs
                INNER JOIN skills s
                    ON rrs.skill_id = s.skill_id
                WHERE rrs.role_id = %s
                ORDER BY rrs.importance DESC
                """,
                (role_id,)
            )

            student_skills = run_query(
                """
                SELECT
                    skill_id,
                    proficiency_level
                FROM student_skills
                WHERE student_id = %s
                """,
                (student_id,)
            )

            st.subheader(selected_role)

            description = roles.loc[
                roles["role_id"] == role_id,
                "role_description"
            ].iloc[0]

            st.write(description)

            if required.empty:

                st.warning("No required skills mapped for this role.")

            else:

                if student_skills.empty:
                    matched_ids = set()
                else:
                    matched_ids = set(
                        student_skills["skill_id"].astype(int)
                    )

                required_ids = set(
                    required["skill_id"].astype(int)
                )

                matched = required_ids.intersection(matched_ids)

                missing = required_ids.difference(matched_ids)

                percentage = (
                    len(matched) / len(required_ids) * 100
                )

                col1, col2, col3 = st.columns(3)

                col1.metric("Skill Match", f"{percentage:.1f}%")
                col2.metric("Matched Skills", len(matched))
                col3.metric("Missing Skills", len(missing))

                st.progress(int(percentage))

                st.subheader("Required Skills")

                st.dataframe(
                    required[
                        [
                            "skill_name",
                            "required_level",
                            "importance"
                        ]
                    ],
                    use_container_width=True,
                    hide_index=True
                )

                st.subheader("Missing Skills")

                if missing:

                    missing_names = required[
                        required["skill_id"].isin(missing)
                    ]["skill_name"].tolist()

                    for skill in missing_names:
                        st.warning(skill)

                else:

                    st.success("You have all mapped required skills!")


# =====================================================
# LEARNING ROADMAP
# =====================================================

elif page == "Learning Roadmap":

    st.header("📚 Learning Roadmap")

    profile = run_query(
        """
        SELECT department
        FROM students
        WHERE student_id = %s
        """,
        (student_id,)
    )

    roles = run_query(
        """
        SELECT DISTINCT
            jr.role_id,
            jr.role_name
        FROM job_roles jr
        INNER JOIN role_department rd
            ON jr.role_id = rd.role_id
        INNER JOIN role_required_skills rrs
            ON jr.role_id = rrs.role_id
        WHERE rd.department = %s
        ORDER BY jr.role_name
        """,
        (profile.iloc[0]["department"],)
    ) if not profile.empty else pd.DataFrame()

    if roles.empty:

        st.warning("No career roles available.")

    else:

        role_name = st.selectbox(
            "Select Career Role",
            roles["role_name"].tolist()
        )

        role_id = int(
            roles.loc[
                roles["role_name"] == role_name,
                "role_id"
            ].iloc[0]
        )

        required = run_query(
            """
            SELECT DISTINCT
                s.skill_id,
                s.skill_name
            FROM role_required_skills rrs
            INNER JOIN skills s
                ON rrs.skill_id = s.skill_id
            WHERE rrs.role_id = %s
            """,
            (role_id,)
        )

        completed = run_query(
            """
            SELECT skill_id
            FROM student_skills
            WHERE student_id = %s
            """,
            (student_id,)
        )

        if completed.empty:
            completed_ids = set()
        else:
            completed_ids = set(
                completed["skill_id"].astype(int)
            )

        missing_skills = required[
            ~required["skill_id"].isin(completed_ids)
        ]

        if missing_skills.empty:

            st.success("No skill gap found for this role.")

        else:

            st.subheader("Recommended Learning Resources")

            for _, skill in missing_skills.iterrows():

                st.markdown(
                    f"### {skill['skill_name']}"
                )

                resources = run_query(
                    """
                    SELECT
                        resource_title,
                        resource_type,
                        resource_url,
                        difficulty_level,
                        estimated_hours,
                        is_free
                    FROM learning_resources
                    WHERE skill_id = %s
                    ORDER BY estimated_hours
                    """,
                    (int(skill["skill_id"]),)
                )

                if resources.empty:

                    st.info("No resources available.")

                else:

                    st.dataframe(
                        resources,
                        use_container_width=True,
                        hide_index=True
                    )

                    for _, resource in resources.iterrows():

                        if resource["resource_url"]:

                            st.markdown(
                                f"[Open Resource]({resource['resource_url']})"
                            )
# ====================================================
# STUDENT PROFILE
# ====================================================
elif page == "Student Profile":

    st.header("👨‍🎓 Student Profile")

    profile = run_query(
        """
        SELECT
            student_id,
            student_name,
            email,
            department,
            graduation_year
        FROM students
        WHERE student_id = %s
        """,
        (student_id,)
    )

    if not profile.empty:

        current = profile.iloc[0]

        st.subheader("Personal Information")

        st.markdown("### 🆔 Student ID")
        st.info(f"Your Student ID: {current['student_id']}")

        name = st.text_input(
            "Student Name",
            value=current["student_name"] or ""
        )

        email = st.text_input(
            "Email",
            value=current["email"] or ""
        )

        departments = [
            "CSE", "IT", "AI & DS", "ECE",
            "EEE", "Civil", "Mechanical", "Other"
        ]

        current_department = current["department"]

        if current_department not in departments:
            current_department = "Other"

        department = st.selectbox(
            "Department",
            departments,
            index=departments.index(current_department)
        )

        year = st.number_input(
            "Graduation Year",
            min_value=2026,
            max_value=2040,
            value=int(current["graduation_year"] or 2028)
        )

        if st.button("Update Profile"):

            try:
                execute_query(
                    """
                    UPDATE students
                    SET student_name = %s,
                        email = %s,
                        department = %s,
                        graduation_year = %s
                    WHERE student_id = %s
                    """,
                    (name, email, department, year, student_id)
                )

                st.success("Student Profile Updated Successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Profile Update Error: {e}")

    else:
        st.warning("Student profile not found.")

# =====================================================
# STUDENT PERFORMANCE
# =====================================================
elif page == "Student Performance":

    st.header("📊 Student Performance")

    profile = run_query(
        """
        SELECT
            student_name,
            department,
            graduation_year
        FROM students
        WHERE student_id = %s
        """,
        (student_id,)
    )

    if not profile.empty:

        st.subheader("Student Information")

        st.dataframe(
            profile,
            use_container_width=True,
            hide_index=True
        )

        skill_details = run_query(
            """
            SELECT
                s.skill_name,
                ss.proficiency_level,
                ss.years_experience
            FROM student_skills ss
            INNER JOIN skills s
                ON s.skill_id = ss.skill_id
            WHERE ss.student_id = %s
            ORDER BY s.skill_name
            """,
            (student_id,)
        )

        st.subheader("Your Skill Details")

        if not skill_details.empty:

            st.dataframe(
                skill_details,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "Complete your Skill Assessment to see performance."
            )

        st.subheader("Learning Completion")

        progress_details = run_query(
            """
            SELECT
                s.skill_name,
                slp.is_completed
            FROM student_learning_progress slp
            INNER JOIN skills s
                ON s.skill_id = slp.skill_id
            WHERE slp.student_id = %s
            ORDER BY s.skill_name
            """,
            (student_id,)
        )

        if not progress_details.empty:

            st.dataframe(
                progress_details,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No learning progress recorded yet.")
elif page == "Student Performance":

    st.header("📊 Student Performance")

    profile = run_query(
        """
        SELECT
            student_name,
            department,
            graduation_year
        FROM students
        WHERE student_id = %s
        """,
        (student_id,)
    )

    if not profile.empty:

        st.subheader("Student Information")

        st.dataframe(
            profile,
            use_container_width=True,
            hide_index=True
        )

        skill_details = run_query(
            """
            SELECT
                s.skill_name,
                ss.proficiency_level,
                ss.years_experience
            FROM student_skills ss
            INNER JOIN skills s
                ON s.skill_id = ss.skill_id
            WHERE ss.student_id = %s
            ORDER BY s.skill_name
            """,
            (student_id,)
        )

        st.subheader("Your Skill Details")

        if not skill_details.empty:

            st.dataframe(
                skill_details,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "Complete your Skill Assessment to see performance."
            )

        st.subheader("Learning Completion")

        progress_details = run_query(
            """
            SELECT
                s.skill_name,
                slp.is_completed
            FROM student_learning_progress slp
            INNER JOIN skills s
                ON s.skill_id = slp.skill_id
            WHERE slp.student_id = %s
            ORDER BY s.skill_name
            """,
            (student_id,)
        )

        if not progress_details.empty:

            st.dataframe(
                progress_details,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No learning progress recorded yet.")


# =====================================================
# LEARNING PROGRESS
# =====================================================

elif page == "Learning Progress":

    st.header("📈 Learning Progress")

    skills = run_query(
        """
        SELECT
            s.skill_id,
            s.skill_name
        FROM student_skills ss
        INNER JOIN skills s
            ON ss.skill_id = s.skill_id
        WHERE ss.student_id = %s
        ORDER BY s.skill_name
        """,
        (student_id,)
    )

    if skills.empty:

        st.warning("Complete your Skill Assessment first.")

    else:

        skill_options = {
            row["skill_name"]: int(row["skill_id"])
            for _, row in skills.iterrows()
        }

        selected_skill = st.selectbox(
            "Select Skill",
            list(skill_options.keys())
        )

        skill_id = skill_options[selected_skill]

        progress = st.selectbox(
            "Learning Status",
            ["Not Completed", "Completed"]
        )

        is_completed = (
            1 if progress == "Completed" else 0
        )

        if st.button("Save Learning Progress"):

            existing = run_query(
                """
                SELECT progress_id
                FROM student_learning_progress
                WHERE student_id = %s
                  AND skill_id = %s
                """,
                (student_id, skill_id)
            )

            if existing.empty:

                execute_query(
                    """
                    INSERT INTO student_learning_progress
                    (
                        student_id,
                        skill_id,
                        is_completed,
                        completed_at
                    )
                    VALUES (
                        %s,
                        %s,
                        %s,
                        CASE
                            WHEN %s = 1 THEN CURRENT_TIMESTAMP
                            ELSE NULL
                        END
                    )
                    """,
                    (
                        student_id,
                        skill_id,
                        is_completed,
                        is_completed
                    )
                )

            else:

                execute_query(
                    """
                    UPDATE student_learning_progress
                    SET
                        is_completed = %s,
                        completed_at = CASE
                            WHEN %s = 1 THEN CURRENT_TIMESTAMP
                            ELSE NULL
                        END
                    WHERE student_id = %s
                      AND skill_id = %s
                    """,
                    (
                        is_completed,
                        is_completed,
                        student_id,
                        skill_id
                    )
                )

            st.session_state["success_message"]="Learning progress saved successfully!"

            st.rerun()

    st.subheader("Your Progress History")

    history = run_query(
        """
        SELECT
            s.skill_name,
            slp.is_completed,
            slp.completed_at
        FROM student_learning_progress slp
        INNER JOIN skills s
            ON slp.skill_id = s.skill_id
        WHERE slp.student_id = %s
        ORDER BY s.skill_name
        """,
        (student_id,)
    )

    if not history.empty:

        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No learning history available.")


# =====================================================
# ADMIN DASHBOARD
# =====================================================

elif page == "Admin Dashboard":

    st.header("🛠️ Admin Dashboard")

    st.warning(
        "This is a basic project overview. "
        "It is not protected by a separate administrator login."
    )

    try:

        total_students = run_query(
            "SELECT COUNT(*) AS total FROM students"
        )

        total_skills = run_query(
            "SELECT COUNT(*) AS total FROM skills"
        )

        total_roles = run_query(
            "SELECT COUNT(*) AS total FROM job_roles"
        )

        total_resources = run_query(
            "SELECT COUNT(*) AS total FROM learning_resources"
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Students",
            int(total_students.iloc[0]["total"])
        )

        col2.metric(
            "Total Skills",
            int(total_skills.iloc[0]["total"])
        )

        col3.metric(
            "Career Roles",
            int(total_roles.iloc[0]["total"])
        )

        col4.metric(
            "Learning Resources",
            int(total_resources.iloc[0]["total"])
        )

        st.subheader("Registered Students")

        student_data = run_query(
            """
            SELECT
                student_id,
                student_name,
                email,
                department,
                graduation_year
            FROM students
            ORDER BY student_id
            """
        )

        st.dataframe(
            student_data,
            use_container_width=True,
            hide_index=True
        )

    except Exception as e:

        st.error(f"Admin Dashboard Error: {e}")


# =====================================================
# FOOTER
# =====================================================

st.sidebar.divider()

st.sidebar.caption(
    "CareerPath AI | Student Career Guidance System"
)

st.caption(
    "CareerPath AI - AI Based Student Career Guidance System"
)
if st.session_state.get("success_message"):
    st.success(st.session_state.pop("success_message"))
import mysql.connector


def get_connection(db_password):
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=db_password,
        database="careerpath_ai"
    )


def analyze_career(student_id, db_password):

    connection = get_connection(db_password)
    cursor = connection.cursor(dictionary=True)

    try:
        # 1. STUDENT PROFILE
        cursor.execute("""
            SELECT *
            FROM students
            WHERE student_id = %s
        """, (student_id,))

        student = cursor.fetchone()

        if not student:
            return None

        # 2. STUDENT SKILLS
        cursor.execute("""
            SELECT s.skill_name,
                   ss.proficiency_level,
                   ss.years_experience
            FROM student_skills ss
            JOIN skills s ON ss.skill_id = s.skill_id
            WHERE ss.student_id = %s
        """, (student_id,))

        student_skills = cursor.fetchall()

        student_skill_names = {
            item["skill_name"] for item in student_skills
        }

        # 3. JOB ROLE REQUIREMENTS
        cursor.execute("""
            SELECT
                jr.role_id,
                jr.role_name,
                s.skill_name,
                rrs.required_level,
                rrs.importance
            FROM role_required_skills rrs
            JOIN job_roles jr
                ON rrs.role_id = jr.role_id
            JOIN skills s
                ON rrs.skill_id = s.skill_id
            ORDER BY jr.role_id
        """)

        requirements = cursor.fetchall()

        # 4. CAREER ANALYSIS
        role_data = {}

        for item in requirements:
            role = item["role_name"]

            if role not in role_data:
                role_data[role] = []

            role_data[role].append(item)

        recommendations = []

        for role, required_skills in role_data.items():

            matched = []
            missing = []

            for item in required_skills:
                if item["skill_name"] in student_skill_names:
                    matched.append(item)
                else:
                    missing.append(item)

            total = len(required_skills)
            score = (
                len(matched) / total * 100
                if total else 0
            )

            recommendations.append({
                "role": role,
                "score": round(score, 2),
                "matched": matched,
                "missing": missing
            })

        recommendations.sort(
            key=lambda x: x["score"],
            reverse=True
        )

        if not recommendations:
            return {
                "student": student,
                "student_skills": student_skills,
                "recommendations": [],
                "best": None,
                "resources": [],
                "roadmap": []
            }

        # 5. BEST JOB ROLE
        best = recommendations[0]

        # 6. LEARNING RESOURCES
        resources = []

        for item in best["missing"]:
            cursor.execute("""
                SELECT skill_id
                FROM skills
                WHERE skill_name = %s
            """, (item["skill_name"],))

            result = cursor.fetchone()

            if result:
                cursor.execute("""
                    SELECT *
                    FROM learning_resources
                    WHERE skill_id = %s
                """, (result["skill_id"],))

                resources.extend(cursor.fetchall())

        # 7. 30-DAY ROADMAP
        roadmap = []
        missing_skills = best["missing"]

        if missing_skills:
            for index, item in enumerate(missing_skills):
                start_day = index * 30 // len(missing_skills) + 1
                end_day = (index + 1) * 30 // len(missing_skills)

                roadmap.append({
                    "start_day": start_day,
                    "end_day": end_day,
                    "skill": item["skill_name"],
                    "priority": item["importance"]
                })

        return {
            "student": student,
            "student_skills": student_skills,
            "recommendations": recommendations,
            "best": best,
            "resources": resources,
            "roadmap": roadmap
        }

    finally:
        cursor.close()
        connection.close()
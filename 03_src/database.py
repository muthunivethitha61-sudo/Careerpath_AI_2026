import mysql.connector

# DATABASE CONNECTION
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Nivi@2007",
        database="careerpath_ai"
    )


# MAIN CAREER ANALYSIS
def analyze_career(student_id):

    connection = get_connection()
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
            print("Student not found!")
            return

        print("\n===== STUDENT PROFILE =====")
        print(student)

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

        print("\n===== STUDENT SKILLS =====")
        for skill in student_skills:
            print(skill)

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

        # 4. SKILL GAP + MATCH SCORE
        role_data = {}

        for item in requirements:

            role = item["role_name"]

            if role not in role_data:
                role_data[role] = []

            role_data[role].append(item)

        print("\n===== CAREER ROLE ANALYSIS =====")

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
            score = (len(matched) / total) * 100 if total else 0

            recommendations.append({
                "role": role,
                "score": score,
                "missing": missing
            })

            print(f"\nJob Role: {role}")
            print(f"Skill Match: {score:.2f}%")
            print("Matched Skills:",
                  [x["skill_name"] for x in matched])
            print("Missing Skills:",
                  [x["skill_name"] for x in missing])

        # 5. BEST JOB ROLE
        recommendations.sort(
            key=lambda x: x["score"],
            reverse=True
        )

        best = recommendations[0]

        print("\n===== BEST MATCHING JOB ROLE =====")
        print("Recommended Role:", best["role"])
        print(f"Match Score: {best['score']:.2f}%")

        # 6. LEARNING RESOURCES
        print("\n===== LEARNING RESOURCES =====")

        missing_skills = best["missing"]

        resource_skill_ids = []

        for item in missing_skills:
            cursor.execute("""
                SELECT skill_id
                FROM skills
                WHERE skill_name = %s
            """, (item["skill_name"],))

            result = cursor.fetchone()

            if result:
                resource_skill_ids.append(result["skill_id"])

        resources = []

        for skill_id in resource_skill_ids:
            cursor.execute("""
                SELECT *
                FROM learning_resources
                WHERE skill_id = %s
            """, (skill_id,))

            resources.extend(cursor.fetchall())

        for resource in resources:
            print(resource)

        # 7. 30-DAY LEARNING ROADMAP
        print("\n===== 30-DAY LEARNING ROADMAP =====")

        if missing_skills:

            for index, item in enumerate(missing_skills):
                start_day = index * 30 // len(missing_skills) + 1
                end_day = (index + 1) * 30 // len(missing_skills)

                print(
                    f"Day {start_day}-{end_day}: "
                    f"Learn {item['skill_name']} "
                    f"(Priority: {item['importance']})"
                )

        else:
            print("No skill gaps found!")

    finally:
        cursor.close()
        connection.close()


# RUN PROJECT
if __name__ == "__main__":
    analyze_career(2)
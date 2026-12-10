from fastapi import FastAPI,HTTPException

app = FastAPI()

total_course_fee = {
    "Python": 12000,
    "Playwright": 15000,
    "FastAPI": 10000
}

allowed_status = ["Active", "Completed", "Cancelled"]

@app.get("/")
async def root():
    return "welcome to course enrollments"

@app.get("/enrollments")
async def get_enrollments():
    return read_from_csv('enrollments.csv')

@app.get("/enrollments/{enrollment_id}")
async def get_enrollment_by_id(enrollment_id: str):
    return find_enrollment_by_id(enrollment_id)

@app.post("/enrollments")
async def create_enrollment(enrollment: dict):
    return append_to_csv('enrollments.csv', enrollment)

@app.put("/enrollments/{enrollment_id}")
async def update_enrollment(enrollment_id: str, enrollment: dict):
    return replace_row_in_csv('enrollments.csv', enrollment_id, enrollment)

@app.patch("/enrollments/{enrollment_id}")
async def patch_enrollment(enrollment_id: str, enrollment: dict):
    return patch_row_in_csv('enrollments.csv', enrollment_id, enrollment)

@app.delete("/enrollments/{enrollment_id}")
async def delete_enrollment(enrollment_id: str):
    return delete_from_csv('enrollments.csv', enrollment_id)






def read_from_csv(file_path):
    """
    Reads a CSV file and returns its contents as a list of dictionaries.

    :param file_path: The path to the CSV file.
    :return: A list of dictionaries representing the rows in the CSV file.
    """
    import csv

    data = []
    with open(file_path, mode='r', newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            data.append(row)

    return data


def find_enrollment_by_id(enrollment_id: str):
    enrollments = read_from_csv('enrollments.csv')
    for enrollment in enrollments:
        if enrollment['enrollment_id'] == enrollment_id:
            return enrollment
    return {"enrollment not found"}


def append_to_csv(file_path, new_enrollment):
    """
    Appends new records to a CSV file.

    :param file_path: The path to the CSV file.
    :param new_records: A list of dictionaries representing the new records to append.
    """
    import csv

    # Read existing data from the CSV file
    data = read_from_csv(file_path)

    # Check Duplicate Enrollment ID
    if check_duplicate_enrollment_id(file_path, new_enrollment['enrollment_id']):
        return {"error": "Enrollment ID already exists."}

    if new_enrollment['status'] not in ['Active']:
        return {"error": "Invalid status. Must be 'Active'"}

    if check_duplicate_email(file_path, new_enrollment['email']):
        return {"error": "Email already exists.", "status_code": 409}

    # Append the new records
    data.append(new_enrollment)

    # Write the updated data back to the CSV file
    with open(file_path, mode='w', newline='', encoding='utf-8') as csvfile:
        fieldnames = data[0].keys() if data else new_enrollment[0].keys()
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

    return data


def check_duplicate_enrollment_id(file_path, enrollment_id):
    """
    Checks if an enrollment ID already exists in the CSV file.

    :param file_path: The path to the CSV file.
    :param enrollment_id: The enrollment ID to check for duplicates.
    :return: True if the enrollment ID exists, False otherwise.
    """
    enrollments = read_from_csv(file_path)
    for enrollment in enrollments:
        if enrollment['enrollment_id'] == str(enrollment_id):
            return True
    return False


def delete_from_csv(file_path, enrollment_id):
    """
    Deletes a record from a CSV file based on the enrollment ID.

    :param file_path: The path to the CSV file.
    :param enrollment_id: The enrollment ID of the record to delete.
    """
    import csv

    # Read existing data from the CSV file
    data = read_from_csv(file_path)

    if find_enrollment_by_id(enrollment_id) == {"enrollment not found"}:
        return {"error": "Enrollment ID not found."}

    # Filter out the record with the specified enrollment ID
    updated_data = [enrollment for enrollment in data if enrollment['enrollment_id'] != str(enrollment_id)]

    # Write the updated data back to the CSV file
    with open(file_path, mode='w', newline='', encoding='utf-8') as csvfile:
        fieldnames = data[0].keys()
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(updated_data)

    return "Deleted Successfully"


# Column order of enrollments.csv. Rows are always written in this order,
# whatever order the keys arrive in the request body.
FIELDNAMES = ['enrollment_id', 'student_name', 'email', 'course', 'fee_paid', 'status']
EDITABLE_FIELDS = FIELDNAMES[1:]  # enrollment_id comes from the URL and is never changed


def write_csv(file_path, data):
    """Rewrites the whole CSV file with the fixed header."""
    import csv

    with open(file_path, mode='w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(data)


def replace_row_in_csv(file_path, enrollment_id, new_enrollment):
    """
    PUT: replaces the whole record with the given enrollment ID.

    :param file_path: The path to the CSV file.
    :param enrollment_id: The enrollment ID from the URL.
    :param new_enrollment: The full record. Must contain every editable field.
    :return: The updated record, or an error dict.
    """
    enrollment_id = str(enrollment_id)

    if find_enrollment_by_id(enrollment_id) == {"enrollment not found"}:
        raise HTTPException(status_code=404, detail="Enrollment ID not found.")

    # Validate before touching the file
    missing = [field for field in EDITABLE_FIELDS if field not in new_enrollment]
    if missing:
        return {"error": f"PUT requires all fields. Missing: {', '.join(missing)}"}

    unknown = [key for key in new_enrollment if key not in FIELDNAMES]
    if unknown:
        return {"error": f"Unknown fields: {', '.join(unknown)}"}

    if 'enrollment_id' in new_enrollment and str(new_enrollment['enrollment_id']) != enrollment_id:
        return {"error": "enrollment_id in the body does not match the URL."}

    data = read_from_csv(file_path)

    # Build the replacement row; the ID always comes from the URL
    new_row = {field: str(new_enrollment[field]) for field in EDITABLE_FIELDS}
    new_row['enrollment_id'] = enrollment_id

    found = False
    for i, enrollment in enumerate(data):
        if enrollment['enrollment_id'] == enrollment_id:
            data[i] = new_row
            found = True

    if not found:
        return {"error": "Enrollment ID not found."}

    write_csv(file_path, data)
    return new_row


def patch_row_in_csv(file_path, enrollment_id, changes):
    """
    PATCH: updates only the fields present in `changes`; all other fields keep their values.

    :param file_path: The path to the CSV file.
    :param enrollment_id: The enrollment ID from the URL.
    :param changes: The fields to change, e.g. {"fee_paid": 16000}.
    :return: The updated record, or an error dict.
    """
    enrollment_id = str(enrollment_id)

    # Validate before touching the file
    if not changes:
        return {"error": "PATCH body is empty; nothing to update."}

    if 'enrollment_id' in changes:
        return {"error": "enrollment_id cannot be changed."}

    if find_enrollment_by_id(enrollment_id) == {"enrollment not found"}:
        raise HTTPException(status_code=404, detail="Enrollment ID not found.")

    unknown = [key for key in changes if key not in EDITABLE_FIELDS]
    if unknown:
        return {"error": f"Unknown fields: {', '.join(unknown)}"}

    student_course = get_course_name_by_enrollment_id(enrollment_id)
    fee_paid = int(get_fee_paid_by_student(enrollment_id))
    total_course_fee = int(get_total_course_fee(student_course))

    if fee_paid<total_course_fee:
        return {"error": "Cannot update enrollment. Fee not fully paid."}

    data = read_from_csv(file_path)

    updated_row = None
    for enrollment in data:
        if enrollment['enrollment_id'] == enrollment_id:
            for field, value in changes.items():
                enrollment[field] = str(value)
            updated_row = enrollment

    if updated_row is None:
        return {"error": "Enrollment ID not found."}

    write_csv(file_path, data)
    return updated_row

def get_total_course_fee(course_name):
    """
    Returns the total fee for a given course.

    :param course_name: The name of the course.
    :return: The total fee for the course, or None if the course is not found.
    """
    return total_course_fee.get(course_name)


def get_fee_paid_by_student(enrollment_id):
    """
    Returns the fee paid by a student based on their enrollment ID.

    :param enrollment_id: The enrollment ID of the student.
    :return: The fee paid by the student, or None if the enrollment ID is not found.
    """
    enrollments = read_from_csv('enrollments.csv')
    for enrollment in enrollments:
        if enrollment['enrollment_id'] == str(enrollment_id):
            return enrollment.get('fee_paid')
    return None


def get_course_name_by_enrollment_id(enrollment_id):
    """
    Returns the course name for a given enrollment ID.

    :param enrollment_id: The enrollment ID of the student.
    :return: The course name, or None if the enrollment ID is not found.
    """
    enrollments = read_from_csv('enrollments.csv')
    for enrollment in enrollments:
        if enrollment['enrollment_id'] == str(enrollment_id):
            return enrollment.get('course')
    return None

def check_duplicate_email(file_path, email):
    """
    Checks if an email already exists in the CSV file.

    :param file_path: The path to the CSV file.
    :param email: The email to check for duplicates.
    :return: True if the email exists, False otherwise.
    """
    enrollments = read_from_csv(file_path)
    for enrollment in enrollments:
        if enrollment['email'] == email:
            return True
    return False
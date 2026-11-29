from werkzeug.security import generate_password_hash, check_password_hash


class BaseRecord:
    def __init__(self, record_id=None):
        self.__id = record_id

    @property
    def id(self):
        return self.__id


class User(BaseRecord):

    def __init__(
        self,
        name,
        email,
        password_hash,
        role="mahasiswa",
        created_at=None,
        record_id=None
    ):
        super().__init__(record_id)

        self.__name = name
        self.__email = email
        self.__password_hash = password_hash
        self.__role = role
        self.__created_at = created_at

    @property
    def name(self):
        return self.__name

    @property
    def email(self):
        return self.__email

    @property
    def role(self):
        return self.__role

    @staticmethod
    def hash_password(password):
        return generate_password_hash(password)

    def verify_password(self, password):
        return check_password_hash(
            self.__password_hash,
            password
        )

    @classmethod
    def from_row(cls, row):
        return cls(
            record_id=row["id"],
            name=row["name"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            created_at=row["created_at"]
        )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.__name,
            "email": self.__email,
            "role": self.__role,
            "created_at": self.__created_at
        }


class Complaint(BaseRecord):

    def __init__(
        self,
        reporter,
        title,
        category,
        location,
        description,
        severity,
        priority,
        status="Menunggu",
        created_at=None,
        record_id=None,
        user_id=None
    ):
        super().__init__(record_id)

        self.__user_id = user_id
        self.__reporter = reporter
        self.__title = title
        self.__category = category
        self.__location = location
        self.__description = description
        self.__severity = severity
        self.__priority = priority
        self.__status = status
        self.__created_at = created_at

    @staticmethod
    def calculate_priority(severity):
        priority_map = {
            "Ringan": "Rendah",
            "Sedang": "Sedang",
            "Berat": "Tinggi"
        }

        return priority_map.get(severity)

    @classmethod
    def from_row(cls, row):
        return cls(
            record_id=row["id"],
            user_id=row["user_id"],
            reporter=row["reporter"],
            title=row["title"],
            category=row["category"],
            location=row["location"],
            description=row["description"],
            severity=row["severity"],
            priority=row["priority"],
            status=row["status"],
            created_at=row["created_at"]
        )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.__user_id,
            "reporter": self.__reporter,
            "title": self.__title,
            "category": self.__category,
            "location": self.__location,
            "description": self.__description,
            "severity": self.__severity,
            "priority": self.__priority,
            "status": self.__status,
            "created_at": self.__created_at
        }
class BaseRecord:
    def __init__(self, record_id=None):
        self.__id = record_id

    @property
    def id(self):
        return self.__id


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
        record_id=None
    ):
        super().__init__(record_id)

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
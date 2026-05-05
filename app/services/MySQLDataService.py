import pymysql
from .AbstractBaseDataService import AbstractBaseDataService


class MySQLDataService(AbstractBaseDataService):

    def __init__(self, config: dict):
        super().__init__(config)

        self.table_name = config["table_name"]
        self.primary_key_field = config["primary_key_field"]

        self.connection = pymysql.connect(
            host=config.get("host", "localhost"),
            user=config.get("user", "root"),
            password=config.get("password", ""),
            database=config.get("database", "classicmodels"),
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True
        )

    def retrieveByPrimaryKey(self, primary_key: str) -> dict:
        with self.connection.cursor() as cursor:
            sql = f"""
                SELECT *
                FROM {self.table_name}
                WHERE {self.primary_key_field} = %s
            """
            cursor.execute(sql, (primary_key,))
            result = cursor.fetchone()
            return result if result else {}

    def retrieveByTemplate(self, template: dict) -> list[dict]:
        with self.connection.cursor() as cursor:
            if not template:
                sql = f"SELECT * FROM {self.table_name}"
                cursor.execute(sql)
            else:
                conditions = []
                values = []

                for key, value in template.items():
                    conditions.append(f"{key} = %s")
                    values.append(value)

                where_clause = " AND ".join(conditions)
                sql = f"""
                    SELECT *
                    FROM {self.table_name}
                    WHERE {where_clause}
                """
                cursor.execute(sql, tuple(values))

            return cursor.fetchall()

    def create(self, payload: dict) -> str:
        with self.connection.cursor() as cursor:
            columns = list(payload.keys())
            values = list(payload.values())

            column_names = ", ".join(columns)
            placeholders = ", ".join(["%s"] * len(columns))

            sql = f"""
                INSERT INTO {self.table_name} ({column_names})
                VALUES ({placeholders})
            """

            cursor.execute(sql, tuple(values))

            return str(payload.get(self.primary_key_field, ""))

    def updateByPrimaryKey(self, primary_key: str, payload: dict) -> int:
        with self.connection.cursor() as cursor:
            if not payload:
                return 0

            assignments = []
            values = []

            for key, value in payload.items():
                if key != self.primary_key_field:
                    assignments.append(f"{key} = %s")
                    values.append(value)

            if not assignments:
                return 0

            values.append(primary_key)

            set_clause = ", ".join(assignments)

            sql = f"""
                UPDATE {self.table_name}
                SET {set_clause}
                WHERE {self.primary_key_field} = %s
            """

            cursor.execute(sql, tuple(values))
            return cursor.rowcount

    def deleteByPrimaryKey(self, primary_key: str) -> int:
        with self.connection.cursor() as cursor:
            sql = f"""
                DELETE FROM {self.table_name}
                WHERE {self.primary_key_field} = %s
            """

            cursor.execute(sql, (primary_key,))
            return cursor.rowcount
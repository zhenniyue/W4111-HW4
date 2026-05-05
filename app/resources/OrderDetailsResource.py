from __future__ import annotations

from pydantic import BaseModel, Field

from .AbstractBaseResource import AbstractBaseResource
from ..services.MySQLDataService import MySQLDataService


class OrderDetail(BaseModel):
    orderNumber: int | None = None
    productCode: str = ""
    quantityOrdered: int | None = None
    priceEach: float | None = None
    orderLineNumber: int | None = None


class OrderDetailCollection(BaseModel):
    items: list[OrderDetail] = Field(default_factory=list)


class OrderDetailsResource(AbstractBaseResource):
    def __init__(self, config: dict | None = None) -> None:
        cfg = dict(config or {})
        super().__init__(cfg)

        service_config = {
            "host": cfg.get("host", "localhost"),
            "user": cfg.get("user", "root"),
            "password": cfg.get("password", ""),
            "database": cfg.get("database", "classicmodels"),
            "table_name": "orderdetails",
            "primary_key_field": "orderNumber",
        }

        self._service = MySQLDataService(service_config)

    def get(self, template: dict) -> OrderDetailCollection:
        rows = self._service.retrieveByTemplate(template)
        return OrderDetailCollection(
            items=[OrderDetail.model_validate(r) for r in rows]
        )

    def get_by_id(self, id: str) -> OrderDetailCollection:
        rows = self._service.retrieveByTemplate({"orderNumber": int(id)})
        return OrderDetailCollection(
            items=[OrderDetail.model_validate(r) for r in rows]
        )

    def post(self, new_data: OrderDetail) -> str:
        data = new_data.model_dump(exclude_none=True)
        return self._service.create(data)

    def put(self, order_id: str, new_data: OrderDetail) -> int:
        data = new_data.model_dump(exclude_none=True)
        data["orderNumber"] = int(order_id)

        product_code = data.get("productCode")
        if not product_code:
            raise ValueError("productCode is required to update an order detail")

        existing = self._service.retrieveByTemplate({
            "orderNumber": int(order_id),
            "productCode": product_code
        })

        if not existing:
            return 0

        # MySQLDataService only supports single primary key for now.
        # So for orderdetails, we update using template logic later in routes if needed.
        return self._update_by_order_and_product(int(order_id), product_code, data)

    def delete(self, id: str) -> int:
        return self._service.deleteByPrimaryKey(str(id))

    def _update_by_order_and_product(self, order_number: int, product_code: str, payload: dict) -> int:
        assignments = []
        values = []

        for key, value in payload.items():
            if key not in ["orderNumber", "productCode"]:
                assignments.append(f"{key} = %s")
                values.append(value)

        if not assignments:
            return 0

        values.extend([order_number, product_code])

        sql = f"""
            UPDATE orderdetails
            SET {", ".join(assignments)}
            WHERE orderNumber = %s AND productCode = %s
        """

        with self._service.connection.cursor() as cursor:
            cursor.execute(sql, tuple(values))
            return cursor.rowcount
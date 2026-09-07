from sqlalchemy.orm import Session

from app.models.chart_of_account import ChartOfAccount


class ChartOfAccountsService:

    def __init__(self, db: Session):
        self.db = db

    def get_by_code(
        self,
        code: str,
    ):
        return (
            self.db.query(ChartOfAccount)
            .filter(
                ChartOfAccount.code == code
            )
            .first()
        )

    def get_all(self):
        return (
            self.db.query(ChartOfAccount)
            .order_by(
                ChartOfAccount.code
            )
            .all()
        )
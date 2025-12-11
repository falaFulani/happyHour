import os
import sys
from datetime import date

import pandas as pd

# Ensure project root is on sys.path so `app` and `models` can be imported
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app  # noqa: E402
from extensions import db  # noqa: E402
from models import Person, Village, Round, Contribution  # noqa: E402


app = create_app()


def import_excel(path: str) -> None:
    df = pd.read_excel(path)

    # Normalize column names: strip spaces and lowercase for flexible matching
    df = df.rename(columns=lambda c: str(c).strip().lower())
    # Drop unnamed index-like columns
    df = df[[c for c in df.columns if not c.startswith("unnamed:")]]

    # Map expected logical fields to actual column names in the sheet.
    col_map = {
        "name": "name",
        "village": "village",  # textual village name
    }

    # Validate required columns
    missing_required = [col_map["name"], col_map["village"]]
    missing = [c for c in missing_required if c not in df.columns]
    if missing:
        raise KeyError(
            f"Missing required columns {missing}. Found columns: {list(df.columns)}"
        )

    # Identify round/amount columns: "1st", "2nd", "3rd", "4th", ..., "25th"
    round_columns = [
        c
        for c in df.columns
        if c not in (col_map["name"], col_map["village"])
        and c[0].isdigit()
    ]

    today = date.today()
    current_year = today.year

    with app.app_context():
        for _, row in df.iterrows():
            village_name = row[col_map["village"]]
            person_name = row[col_map["name"]]

            # Skip rows missing critical fields
            if pd.isna(village_name) or pd.isna(person_name):
                continue

            village_name = str(village_name).strip()
            person_name = str(person_name).strip()

            if not village_name or not person_name:
                continue

            village = Village.query.filter_by(name=village_name).first()
            if not village:
                village = Village(name=village_name)
                db.session.add(village)
                db.session.commit()

            person = Person.query.filter_by(name=person_name).first()
            if not person:
                person = Person(name=person_name, village_id=village.id, active=True)
                db.session.add(person)
                db.session.commit()

            # For each round column, create/get a Round and insert a Contribution
            for col in round_columns:
                raw_amount = row[col]
                if pd.isna(raw_amount):
                    continue

                try:
                    amount = float(raw_amount)
                except (TypeError, ValueError):
                    continue

                # Skip zero/negative contributions
                if amount <= 0:
                    continue

                round_name = col  # e.g. "1st", "2nd"

                round_obj = (
                    Round.query.filter_by(
                        name=round_name, village_id=village.id, year=current_year
                    ).first()
                )
                if not round_obj:
                    round_obj = Round(
                        name=round_name,
                        year=current_year,
                        village_id=village.id,
                        start_date=today,
                        end_date=today,
                    )
                    db.session.add(round_obj)
                    db.session.commit()

                contribution = Contribution(
                    person_id=person.id,
                    round_id=round_obj.id,
                    amount=amount,
                    date=today,
                )
                db.session.add(contribution)
                db.session.commit()


if __name__ == "__main__":
    # If a path is provided, use it; otherwise default to members.xlsx in project root
    if len(sys.argv) == 2:
        excel_path = sys.argv[1]
    else:
        excel_path = os.path.join(BASE_DIR, "members.xlsx")

    import_excel(excel_path)
    print(f"Excel file imported successfully from: {excel_path}")
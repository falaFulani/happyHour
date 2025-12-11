from extensions import db 

class Round(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    village_id = db.Column(db.Integer, db.ForeignKey('village.id'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    contributions = db.relationship('Contribution', backref='round', lazy=True)
    
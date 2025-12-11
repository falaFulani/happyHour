from extensions import db 

class Person(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    village_id = db.Column(db.Integer, db.ForeignKey('village.id'), nullable=False)
    active = db.Column(db.Boolean, nullable=False, default=True)
    contributions = db.relationship('Contribution', backref='person', lazy=True)
    # Convenience relationship to rounds via contributions (read-only)
    rounds = db.relationship(
        'Round',
        secondary='contribution',
        primaryjoin='Person.id==Contribution.person_id',
        secondaryjoin='Round.id==Contribution.round_id',
        viewonly=True,
        lazy=True,
    )
    
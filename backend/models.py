from db import db
from datetime import datetime

class Link(db.Model):
    __tablename__ = "links"
    code = db.Column(db.String(32), primary_key=True)
    long_url = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=True)
    clicks = db.relationship("Click", backref="link", lazy="dynamic", cascade="all, delete-orphan")

class Click(db.Model):
    __tablename__ = "clicks"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    code = db.Column(db.String(32), db.ForeignKey("links.code"), index=True, nullable=False)
    ts = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    user_agent = db.Column(db.Text, nullable=True)
    ip = db.Column(db.String(64), nullable=True)

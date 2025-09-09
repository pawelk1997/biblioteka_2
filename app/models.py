from app import db
from datetime import datetime

books_authors = db.Table('books_authors',
    db.Column('book_id', db.Integer, db.ForeignKey('book.id'), primary_key=True),
    db.Column('author_id', db.Integer, db.ForeignKey('author.id'), primary_key=True)
)

class Author(db.Model):
    __tablename__ = 'author'
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(64), nullable=False)
    last_name = db.Column(db.String(64), nullable=False)
    
    def __repr__(self):
        return f'<Author {self.first_name} {self.last_name}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'first_name': self.first_name,
            'last_name': self.last_name
        }
    
class Book(db.Model):
    __tablename__ = 'book'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(128), nullable=False)
    published_year = db.Column(db.Integer)
    read = db.Column(db.Boolean, default=False)
    authors = db.relationship('Author', secondary=books_authors, backref=db.backref('books', lazy='dynamic'))
    loans = db.relationship('Loan', backref='book', lazy='dynamic')
    
    def __repr__(self):
        return f'<Book {self.title}>'

    def is_loaned(self):
        return self.loans.filter_by(return_date=None).first() is not None

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'authors': [author.to_dict() for author in self.authors],
            'published_year': self.published_year,
            'read': self.read,
            'is_loaned': self.is_loaned()
        }

class Loan(db.Model):
    __tablename__ = 'loan'
    id = db.Column(db.Integer, primary_key=True)
    borrower_name = db.Column(db.String(128), nullable=False)
    loan_date = db.Column(db.DateTime, default=datetime.utcnow)
    return_date = db.Column(db.DateTime)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'))
    
    def __repr__(self):
        return f'<Loan {self.borrower_name} on {self.loan_date}>'
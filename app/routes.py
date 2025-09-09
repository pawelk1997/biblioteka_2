from flask import Blueprint, jsonify, request, render_template, redirect, url_for, abort
from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Optional, NumberRange
from typing import Dict, Any
from app import db
from app.models import Book, Author, Loan
from datetime import datetime

bp = Blueprint('main', __name__)

class BookForm(FlaskForm):
    title = StringField("Tytuł", validators=[DataRequired()])
    authors = StringField("Autorzy (rozdzieleni przecinkiem)", validators=[DataRequired()])
    year = IntegerField("Rok wydania", validators=[Optional(), NumberRange(min=0, max=9999)])
    read = BooleanField("Przeczytana?")
    submit = SubmitField("Zapisz")

class LoanForm(FlaskForm):
    borrower_name = StringField("Pożyczający", validators=[DataRequired()])
    submit = SubmitField("Pożycz")


def process_authors(author_str: str):
    author_names = [name.strip() for name in author_str.split(',')]
    authors = []
    for name in author_names:
        name_parts = name.split()
        first_name = name_parts[0] if name_parts else ''
        last_name = ' '.join(name_parts[1:]) if len(name_parts) > 1 else ''
        
        author = Author.query.filter_by(first_name=first_name, last_name=last_name).first()
        if not author:
            author = Author(first_name=first_name, last_name=last_name)
            db.session.add(author)
        authors.append(author)
    return authors


@bp.route("/", methods=["GET", "POST"])
def index():
    form = BookForm()
    if form.validate_on_submit():
        authors = process_authors(form.authors.data)
        book = Book(
            title=form.title.data,
            published_year=form.year.data,
            read=bool(form.read.data),
            authors=authors
        )
        db.session.add(book)
        db.session.commit()
        return redirect(url_for("main.index"))
    
    books = Book.query.all()
    return render_template("list.html", form=form, books=books)

@bp.route("/edit/<int:book_id>/", methods=["GET", "POST"])
def edit(book_id: int):
    book = Book.query.get_or_404(book_id)
    form = BookForm(data={
        'title': book.title,
        'authors': ", ".join([f"{a.first_name} {a.last_name}" for a in book.authors]),
        'year': book.published_year,
        'read': book.read
    })
    
    if form.validate_on_submit():
        authors = process_authors(form.authors.data)
        book.title = form.title.data
        book.authors = authors
        book.published_year = form.year.data
        book.read = bool(form.read.data)
        db.session.commit()
        return redirect(url_for("main.index"))
    
    return render_template("edit.html", form=form, book_id=book_id)

@bp.route("/delete/<int:book_id>/", methods=["POST"])
def delete(book_id: int):
    book = Book.query.get_or_404(book_id)
    db.session.delete(book)
    db.session.commit()
    return redirect(url_for("main.index"))

@bp.route("/loan/<int:book_id>/", methods=["GET", "POST"])
def loan(book_id: int):
    book = Book.query.get_or_404(book_id)
    form = LoanForm()
    if form.validate_on_submit():
        loan_record = Loan(borrower_name=form.borrower_name.data, book=book)
        db.session.add(loan_record)
        db.session.commit()
        return redirect(url_for("main.index"))
    
    return render_template("loan.html", form=form, book=book)

@bp.route("/return/<int:book_id>/", methods=["POST"])
def return_book(book_id: int):
    loan_record = Loan.query.filter_by(book_id=book_id, return_date=None).first_or_404()
    loan_record.return_date = datetime.utcnow()
    db.session.commit()
    return redirect(url_for("main.index"))


@bp.get("/api/books")
def api_list_books():
    books = Book.query.all()
    return jsonify([book.to_dict() for book in books])

@bp.post("/api/books")
def api_create_book():
    data: Dict[str, Any] = request.get_json(force=True, silent=True) or {}
    
    if not data.get("title") or not data.get("authors"):
        return jsonify({"error": "Pola 'title' i 'authors' są wymagane."}), 400
    
    authors = process_authors(data.get("authors"))
    
    book = Book(
        title=data.get("title"),
        authors=authors,
        published_year=data.get("year"),
        read=bool(data.get("read", False))
    )
    db.session.add(book)
    db.session.commit()
    return jsonify(book.to_dict()), 201

@bp.get("/api/books/<int:book_id>")
def api_get_book(book_id: int):
    book = Book.query.get_or_404(book_id)
    return jsonify(book.to_dict())

@bp.put("/api/books/<int:book_id>")
def api_update_book(book_id: int):
    book = Book.query.get_or_404(book_id)
    data: Dict[str, Any] = request.get_json(force=True, silent=True) or {}
    
    book.title = data.get("title", book.title)
    if "authors" in data:
        book.authors = process_authors(data.get("authors"))
    book.published_year = data.get("year", book.published_year)
    book.read = bool(data.get("read", book.read))
    
    db.session.commit()
    return jsonify(book.to_dict())

@bp.delete("/api/books/<int:book_id>")
def api_delete_book(book_id: int):
    book = Book.query.get_or_404(book_id)
    db.session.delete(book)
    db.session.commit()
    return "", 204

@bp.errorhandler(404)
def not_found(err):
    return jsonify({"error": str(err)}), 404 if request.path.startswith("/api/") else (str(err), 404)

@bp.errorhandler(400)
def bad_request(err):
    return jsonify({"error": str(err)}), 400 if request.path.startswith("/api/") else (str(err), 400)
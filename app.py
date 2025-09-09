import os
from app import create_app, db
from app.models import Book, Author, Loan, books_authors

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {'db':db, 'Book':Book, 'Author':Author, 'Loan':Loan, 'books_authors':books_authors}

if __name__ == '__main__':
    app.run(debug=True)
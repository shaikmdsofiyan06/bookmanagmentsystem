from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'smartbooks-secret-key-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)


class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    genre = db.Column(db.String(50), nullable=False)
    rating = db.Column(db.Float, default=0.0)
    description = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(300), default='https://via.placeholder.com/150x200?text=Book')


class Like(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def init_database():
    with app.app_context():
        db.create_all()
        
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', password=generate_password_hash('admin123'), is_admin=True)
            db.session.add(admin)
        
        if Book.query.count() == 0:
            books = [
                Book(title='The Great Gatsby', author='F. Scott Fitzgerald', genre='Fiction', rating=4.5, description='A story of the mysterious Jay Gatsby and his pursuit of the American Dream.', image_url='https://covers.openlibrary.org/b/id/7222246-M.jpg'),
                Book(title='To Kill a Mockingbird', author='Harper Lee', genre='Fiction', rating=4.8, description='A gripping tale of racial injustice and childhood innocence in the American South.', image_url='https://covers.openlibrary.org/b/id/8228691-M.jpg'),
                Book(title='1984', author='George Orwell', genre='Science Fiction', rating=4.7, description='A dystopian masterpiece about totalitarianism and surveillance.', image_url='https://covers.openlibrary.org/b/id/7222246-M.jpg'),
                Book(title='Dune', author='Frank Herbert', genre='Science Fiction', rating=4.6, description='An epic science fiction tale of politics, religion, and ecology.', image_url='https://covers.openlibrary.org/b/id/8091016-M.jpg'),
                Book(title='Pride and Prejudice', author='Jane Austen', genre='Romance', rating=4.4, description='A classic romance novel about love and social class in Regency England.', image_url='https://covers.openlibrary.org/b/id/8479576-M.jpg'),
                Book(title='The Notebook', author='Nicholas Sparks', genre='Romance', description='A touching story of love that transcends memory and time.', image_url='https://covers.openlibrary.org/b/id/8752291-M.jpg', rating=4.2),
                Book(title='Murder on the Orient Express', author='Agatha Christie', genre='Mystery', rating=4.6, description='Hercule Poirot investigates a murder on a snowed-in train.', image_url='https://covers.openlibrary.org/b/id/8951407-M.jpg'),
                Book(title='The Da Vinci Code', author='Dan Brown', genre='Mystery', rating=4.3, description='A thriller involving ancient secrets and religious history.', image_url='https://covers.openlibrary.org/b/id/8257471-M.jpg'),
                Book(title='The Hobbit', author='J.R.R. Tolkien', genre='Fantasy', rating=4.9, description='Bilbo Baggins embarks on an unexpected adventure with dwarves.', image_url='https://covers.openlibrary.org/b/id/8406786-M.jpg'),
                Book(title='Harry Potter and the Sorcerer\'s Stone', author='J.K. Rowling', genre='Fantasy', rating=4.8, description='A young wizard discovers his magical heritage.', image_url='https://covers.openlibrary.org/b/id/10110415-M.jpg'),
                Book(title='Sapiens', author='Yuval Noah Harari', genre='Non-Fiction', rating=4.7, description='A brief history of humankind from the Stone Age to the present.', image_url='https://covers.openlibrary.org/b/id/8406786-M.jpg'),
                Book(title='Atomic Habits', author='James Clear', genre='Non-Fiction', rating=4.6, description='An easy way to build good habits and break bad ones.', image_url='https://covers.openlibrary.org/b/id/8479576-M.jpg'),
            ]
            db.session.add_all(books)
        
        db.session.commit()


@app.route('/')
def index():
    search_query = request.args.get('search', '')
    if search_query:
        books = Book.query.filter(Book.title.ilike(f'%{search_query}%')).all()
    else:
        books = Book.query.all()
    
    popular_books = Book.query.order_by(Book.rating.desc()).limit(6).all()
    
    return render_template('index.html', books=books, popular_books=popular_books, search_query=search_query)


@app.route('/book/<int:book_id>')
def book_detail(book_id):
    book = Book.query.get_or_404(book_id)
    
    genre_books = Book.query.filter(Book.genre == book.genre, Book.id != book.id).limit(4).all()
    
    is_liked = False
    if current_user.is_authenticated:
        like = Like.query.filter_by(user_id=current_user.id, book_id=book_id).first()
        is_liked = bool(like)
    
    return render_template('book_detail.html', book=book, genre_books=genre_books, is_liked=is_liked)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return redirect(url_for('register'))
        
        new_user = User(username=username, password=generate_password_hash(password))
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('index'))
        
        flash('Invalid username or password', 'error')
    
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))


@app.route('/like/<int:book_id>')
@login_required
def like_book(book_id):
    existing_like = Like.query.filter_by(user_id=current_user.id, book_id=book_id).first()
    
    if existing_like:
        db.session.delete(existing_like)
        flash('Book removed from favorites', 'success')
    else:
        new_like = Like(user_id=current_user.id, book_id=book_id)
        db.session.add(new_like)
        flash('Book added to favorites', 'success')
    
    db.session.commit()
    return redirect(url_for('book_detail', book_id=book_id))


@app.route('/my-likes')
@login_required
def my_likes():
    likes = Like.query.filter_by(user_id=current_user.id).all()
    books = [Book.query.get(like.book_id) for like in likes]
    return render_template('my_likes.html', books=books)


@app.route('/recommendations')
def recommendations():
    if current_user.is_authenticated:
        user_likes = Like.query.filter_by(user_id=current_user.id).all()
        if user_likes:
            liked_books = [Book.query.get(like.book_id) for like in user_likes]
            genres = set(book.genre for book in liked_books)
            recommended = Book.query.filter(Book.genre.in_(genres)).limit(6).all()
            return render_template('recommendations.html', books=recommended)
    
    popular_books = Book.query.order_by(Book.rating.desc()).limit(6).all()
    return render_template('recommendations.html', books=popular_books)


@app.route('/add-book', methods=['GET', 'POST'])
@login_required
def add_book():
    if not current_user.is_admin:
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        author = request.form.get('author')
        genre = request.form.get('genre')
        rating = float(request.form.get('rating'))
        description = request.form.get('description')
        
        new_book = Book(title=title, author=author, genre=genre, rating=rating, description=description)
        db.session.add(new_book)
        db.session.commit()
        
        flash('Book added successfully!', 'success')
        return redirect(url_for('index'))
    
    return render_template('add_book.html')


@app.route('/delete-book/<int:book_id>')
@login_required
def delete_book(book_id):
    if not current_user.is_admin:
        flash('Access denied', 'error')
        return redirect(url_for('index'))
    
    book = Book.query.get_or_404(book_id)
    Like.query.filter_by(book_id=book_id).delete()
    db.session.delete(book)
    db.session.commit()
    
    flash('Book deleted successfully!', 'success')
    return redirect(url_for('index'))


if __name__ == '__main__':
    init_database()
    app.run(debug=True)

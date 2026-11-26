
from flask import Flask, render_template, request, session, redirect, url_for, flash
import mysql.connector

from werkzeug.security import generate_password_hash, check_password_hash


import os
import uuid
from werkzeug.utils import secure_filename

app = Flask(__name__)

app.secret_key = "cinebook_admin_secret_key_2026"

UPLOAD_FOLDER = os.path.join('static', 'images')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


def allowed_file(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )

# ==================================
# DATABASE CONNECTION
# ==================================

def get_db_connection():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="12345",
        database="movie_ticket_booking",
        ssl_disabled=True
    )
    return connection


# ==================================
# MOVIE POSTER IMAGES
# ==================================

poster_images = {
    "Avatar": "images/avatar.jpg",
    "Interstellar": "images/interstellar.jpg",
    "Manjummel Boys": "images/manjummel_boys.jpg",
    "Premalu": "images/premalu.jpg",
    "Leo": "images/Leo.jpg",
    "Inception": "images/inception.jpg",
    "Drishyam": "images/Drishyam.jpg",
    "Bangalore Days": "images/bangalore_days.jpg",
    "Jailer": "images/jailer.jpg",
    "Dangal": "images/Dangal.jpg",
    "The Dark Knight": "images/the_dark_knight.jpg",
    "Hridayam": "images/Hridayam.jpg"
}


# ==================================
# HOME PAGE
# ==================================

@app.route('/')
def login():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Movies ORDER BY movie_name")
    movie_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'login.html',
        movies=movie_list,
        poster_images=poster_images
    )


# ==================================
# MOVIE BOOKING PAGE
# ==================================

@app.route('/booking/<int:movie_id>')
def booking(movie_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM Movies WHERE movie_id = %s",
        (movie_id,)
    )

    movie_data = cursor.fetchone()

    cursor.close()
    connection.close()

    if movie_data is None:
        return "Movie not found", 404

    movie = {
        "movie_id": movie_data["movie_id"],
        "name": movie_data["movie_name"],
        "genre": movie_data["genre"],
        "image": (
    f"images/{movie_data['poster_image']}"
    if movie_data.get("poster_image")
    else poster_images.get(movie_data["movie_name"], "")
)
    }

    return render_template(
        'booking.html',
        movie=movie
    )


# ==================================
# THEATRE LIST PAGE
# ==================================

@app.route('/theatres')
def theatres():

    movie_id = request.args.get('movie_id')
    show_date = request.args.get('show_date')

    if not movie_id or not show_date:
        return "Please select a movie and date.", 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT DISTINCT
            Theatres.theatre_id,
            Theatres.theatre_name,
            Theatres.location
        FROM Theatres
        JOIN Shows
            ON Theatres.theatre_id = Shows.theatre_id
        WHERE Shows.movie_id = %s
        AND Shows.show_date = %s
        ORDER BY Theatres.theatre_name
    """, (movie_id, show_date))

    theatre_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'theatres.html',
        theatres=theatre_list,
        movie_id=movie_id,
        show_date=show_date
    )


# ==================================
# SELECTED THEATRE AND AVAILABLE SHOWS
# ==================================

@app.route('/theatre/<int:theatre_id>')
def theatre_shows(theatre_id):

    movie_id = request.args.get('movie_id')
    show_date = request.args.get('show_date')

    if not movie_id or not show_date:
        return "Please select a movie and date.", 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM Theatres WHERE theatre_id = %s",
        (theatre_id,)
    )

    selected_theatre = cursor.fetchone()

    if selected_theatre is None:
        cursor.close()
        connection.close()
        return "Theatre not found", 404

    cursor.execute("""
        SELECT
            Shows.show_id,
            Movies.movie_name,
            Movies.genre,
            Shows.show_date,
            Shows.show_time,
            Shows.ticket_price
        FROM Shows
        JOIN Movies
            ON Shows.movie_id = Movies.movie_id
        WHERE Shows.theatre_id = %s
        AND Shows.movie_id = %s
        AND Shows.show_date = %s
        ORDER BY Shows.show_time
    """, (theatre_id, movie_id, show_date))

    show_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'theatre_shows.html',
        theatre=selected_theatre,
        shows=show_list
    )


# ==================================
# SEAT SELECTION PAGE
# ==================================

@app.route('/seats/<int:show_id>')
def seat_selection(show_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            Shows.show_id,
            Movies.movie_name,
            Shows.show_date,
            Shows.show_time,
            Shows.ticket_price,
            Theatres.theatre_name,
            Theatres.location
        FROM Shows
        JOIN Movies
            ON Shows.movie_id = Movies.movie_id
        JOIN Theatres
            ON Shows.theatre_id = Theatres.theatre_id
        WHERE Shows.show_id = %s
    """, (show_id,))

    show = cursor.fetchone()

    if show is None:
        cursor.close()
        connection.close()
        return "Show not found", 404

    cursor.execute("""
        SELECT seat_number
        FROM Booking_Seats
        WHERE show_id = %s
    """, (show_id,))

    booked_seats = [
        seat["seat_number"]
        for seat in cursor.fetchall()
    ]

    cursor.close()
    connection.close()

    theatre = {
        "theatre_name": show["theatre_name"],
        "location": show["location"]
    }

    return render_template(
        'seats.html',
        show=show,
        theatre=theatre,
        booked_seats=booked_seats
    )


# ==================================
# BOOKING SUMMARY PAGE
# ==================================

@app.route('/summary/<int:show_id>', methods=['POST'])
def booking_summary(show_id):

    selected_seats_text = request.form.get(
        'selected_seats', ''
    )

    selected_seats = list(dict.fromkeys(
        seat.strip()
        for seat in selected_seats_text.split(',')
        if seat.strip()
    ))

    if not selected_seats:
        return "Please select at least one seat.", 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            Shows.show_id,
            Movies.movie_name,
            Shows.show_date,
            Shows.show_time,
            Shows.ticket_price,
            Theatres.theatre_name,
            Theatres.location
        FROM Shows
        JOIN Movies
            ON Shows.movie_id = Movies.movie_id
        JOIN Theatres
            ON Shows.theatre_id = Theatres.theatre_id
        WHERE Shows.show_id = %s
    """, (show_id,))

    show = cursor.fetchone()

    cursor.close()
    connection.close()

    if show is None:
        return "Show not found", 404

    theatre = {
        "theatre_name": show["theatre_name"],
        "location": show["location"]
    }

    total_price = len(selected_seats) * float(
        show["ticket_price"]
    )

    return render_template(
        'summary.html',
        show=show,
        theatre=theatre,
        selected_seats=selected_seats,
        total_price=total_price
    )


# ==================================
# PAYMENT PAGE
# ==================================

@app.route('/payment/<int:show_id>', methods=['POST'])
def payment(show_id):

    selected_seats_text = request.form.get(
        'selected_seats', ''
    )

    selected_seats = list(dict.fromkeys(
        seat.strip()
        for seat in selected_seats_text.split(',')
        if seat.strip()
    ))

    if not selected_seats:
        return "Please select at least one seat.", 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT ticket_price FROM Shows WHERE show_id = %s",
        (show_id,)
    )

    show = cursor.fetchone()

    cursor.close()
    connection.close()

    if show is None:
        return "Show not found.", 404

    total_price = len(selected_seats) * float(
        show["ticket_price"]
    )

    return render_template(
        'payment.html',
        show_id=show_id,
        selected_seats=selected_seats,
        total_price=total_price
    )


# ==================================
# CONFIRM DEMO PAYMENT
# ==================================

@app.route('/confirm-payment/<int:show_id>', methods=['POST'])
def confirm_payment(show_id):

    customer_name = request.form.get(
        'customer_name', ''
    ).strip()

    customer_email = request.form.get(
        'customer_email', ''
    ).strip()

    selected_seats_text = request.form.get(
        'selected_seats', ''
    )

    selected_seats = list(dict.fromkeys(
        seat.strip()
        for seat in selected_seats_text.split(',')
        if seat.strip()
    ))

    payment_method = request.form.get('payment_method')

    if not customer_name or not customer_email or not selected_seats or not payment_method:
        return "Please enter your details, select seats and choose a payment method.", 400

    if payment_method not in ['UPI', 'Card', 'Net Banking']:
        return "Invalid payment method.", 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        # Get complete show and movie details
        cursor.execute("""
            SELECT
                Shows.show_id,
                Movies.movie_name,
                Shows.show_date,
                Shows.show_time,
                Shows.ticket_price,
                Theatres.theatre_name,
                Theatres.location
            FROM Shows
            JOIN Movies
                ON Shows.movie_id = Movies.movie_id
            JOIN Theatres
                ON Shows.theatre_id = Theatres.theatre_id
            WHERE Shows.show_id = %s
        """, (show_id,))

        show = cursor.fetchone()

        if show is None:
            connection.rollback()
            return "Show not found.", 404

        # Check whether selected seats are already booked
        placeholders = ','.join(
            ['%s'] * len(selected_seats)
        )

        cursor.execute(
            f"""
            SELECT seat_number
            FROM Booking_Seats
            WHERE show_id = %s
            AND seat_number IN ({placeholders})
            """,
            (show_id, *selected_seats)
        )

        unavailable_seats = [
            row['seat_number']
            for row in cursor.fetchall()
        ]

        if unavailable_seats:
            connection.rollback()

            return (
                "These seats are already booked: "
                + ', '.join(unavailable_seats),
                409
            )

        # Calculate total amount
        total_amount = show['ticket_price'] * len(selected_seats)

        # Save booking details
        cursor.execute(
            """
            INSERT INTO Bookings
            (
                customer_name,
                customer_email,
                show_id,
                seats,
                total_amount,
                payment_method,
                payment_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                customer_name,
                customer_email,
                show_id,
                len(selected_seats),
                total_amount,
                payment_method,
                'Demo Successful'
            )
        )

        booking_id = cursor.lastrowid

        # Save selected seats
        for seat in selected_seats:

            cursor.execute(
                """
                INSERT INTO Booking_Seats
                (booking_id, show_id, seat_number)
                VALUES (%s, %s, %s)
                """,
                (booking_id, show_id, seat)
            )

        connection.commit()

        # Display complete ticket confirmation
        return render_template(
            'payment_success.html',
            booking_id=booking_id,
            customer_name=customer_name,
            customer_email=customer_email,
            show=show,
            selected_seats=selected_seats,
            total_amount=total_amount,
            payment_method=payment_method
        )

    except mysql.connector.IntegrityError as error:

        connection.rollback()

        print("Seat booking conflict:", error)

        return (
            "Sorry! One or more selected seats have just been booked. "
            "Please go back and select different seats.",
            409
        )

    except Exception as error:

        connection.rollback()

        print("Booking error:", error)

        return (
            "Something went wrong while saving your booking. "
            "Please check the terminal.",
            500
        )

    finally:

        cursor.close()
        connection.close()


# ==================================
# MY BOOKINGS PAGE
# ==================================

@app.route('/my-bookings', methods=['GET', 'POST'])
def my_bookings():

    bookings = []
    searched = False

    if request.method == 'POST':

        customer_email = request.form.get(
            'customer_email', ''
        ).strip()

        if not customer_email or '@' not in customer_email:
            return "Please enter a valid email address.", 400

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute("""
                SELECT
                    Bookings.booking_id,
                    Bookings.customer_name,
                    Bookings.customer_email,
                    Movies.movie_name,
                    Theatres.theatre_name,
                    Theatres.location,
                    Shows.show_date,
                    Shows.show_time,
                    Bookings.seats,
                    Bookings.total_amount,
                    Bookings.payment_method,
                    Bookings.payment_status,
                    GROUP_CONCAT(
                        Booking_Seats.seat_number
                        ORDER BY Booking_Seats.seat_number
                        SEPARATOR ', '
                    ) AS selected_seats

                FROM Bookings

                JOIN Shows
                    ON Bookings.show_id = Shows.show_id

                JOIN Movies
                    ON Shows.movie_id = Movies.movie_id

                JOIN Theatres
                    ON Shows.theatre_id = Theatres.theatre_id

                LEFT JOIN Booking_Seats
                    ON Bookings.booking_id = Booking_Seats.booking_id

                WHERE LOWER(Bookings.customer_email) = LOWER(%s)

                GROUP BY
                    Bookings.booking_id,
                    Bookings.customer_name,
                    Bookings.customer_email,
                    Movies.movie_name,
                    Theatres.theatre_name,
                    Theatres.location,
                    Shows.show_date,
                    Shows.show_time,
                    Bookings.seats,
                    Bookings.total_amount,
                    Bookings.payment_method,
                    Bookings.payment_status

                ORDER BY Bookings.booking_date DESC
            """, (customer_email,))

            bookings = cursor.fetchall()
            searched = True

        finally:
            cursor.close()
            connection.close()

        return render_template(
            'my_bookings.html',
            bookings=bookings,
            searched=searched,
            customer_email=customer_email
        )

    return render_template(
        'my_bookings.html',
        bookings=bookings,
        searched=searched,
        customer_email=''
    )


# ==================================
# ADMIN LOGIN
# ==================================

@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(
                "SELECT * FROM Admins WHERE username = %s",
                (username,)
            )
            admin = cursor.fetchone()

        finally:
            cursor.close()
            connection.close()

        if admin and check_password_hash(admin['password_hash'], password):
            session.clear()
            session['admin_id'] = admin['admin_id']
            session['admin_username'] = admin['username']

            return redirect(url_for('admin_dashboard'))

        flash('Invalid username or password.')

    return render_template('admin_login.html')


# ==================================
# ADMIN DASHBOARD
# ==================================

@app.route('/admin-dashboard')
def admin_dashboard():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("SELECT COUNT(*) AS total_movies FROM Movies")
        total_movies = cursor.fetchone()['total_movies']

        cursor.execute("SELECT COUNT(*) AS total_theatres FROM Theatres")
        total_theatres = cursor.fetchone()['total_theatres']

        cursor.execute("SELECT COUNT(*) AS total_shows FROM Shows")
        total_shows = cursor.fetchone()['total_shows']

        cursor.execute("SELECT COUNT(*) AS total_bookings FROM Bookings")
        total_bookings = cursor.fetchone()['total_bookings']

    finally:
        cursor.close()
        connection.close()

    return render_template(
        'admin_dashboard.html',
        total_movies=total_movies,
        total_theatres=total_theatres,
        total_shows=total_shows,
        total_bookings=total_bookings
    )



# ==================================
# ADMIN MOVIE MANAGEMENT
# ==================================

@app.route('/admin-movies')
def admin_movies():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM Movies
            ORDER BY movie_id DESC
        """)

        movies = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        'admin_movies.html',
        movies=movies,
        poster_images=poster_images
    )


@app.route('/admin-movies/add', methods=['GET', 'POST'])
def add_movie():

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    if request.method == 'POST':

        movie_name = request.form.get('movie_name', '').strip()
        genre = request.form.get('genre', '').strip()
        language = request.form.get('language', '').strip()
        duration = request.form.get('duration', '').strip()
        release_date = request.form.get('release_date', '').strip()
        poster = request.files.get('poster')

        if not all([movie_name, genre, language, duration, release_date]):
            return "Please fill in all movie details.", 400

        if not poster or not poster.filename:
            return "Please select a movie poster.", 400

        if not allowed_file(poster.filename):
            return "Please upload JPG, JPEG, PNG or WEBP images only.", 400

        filename = secure_filename(poster.filename)
        filename = f"{uuid.uuid4().hex}_{filename}"

        poster_path = os.path.join(
            app.config['UPLOAD_FOLDER'],
            filename
        )

        poster.save(poster_path)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO Movies
                (movie_name, genre, language, duration, release_date, poster_image)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                movie_name,
                genre,
                language,
                int(duration),
                release_date,
                filename
            ))

            connection.commit()

        except Exception:
            connection.rollback()
            if os.path.exists(poster_path):
                os.remove(poster_path)
            raise

        finally:
            cursor.close()
            connection.close()

        return redirect(url_for('admin_movies'))

    return render_template('add_movie.html')
# ==================================
# ADMIN LOGOUT
# ==================================

@app.route('/admin-logout')
def admin_logout():

    session.clear()

    return redirect(url_for('admin_login'))


# ==================================
# RUN APPLICATION
# ==================================

if __name__ == '__main__':
    app.run(debug=True)

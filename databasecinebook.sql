

CREATE DATABASE IF NOT EXISTS movie_ticket_booking;

USE movie_ticket_booking;


-- 1. MOVIES TABLE

CREATE TABLE IF NOT EXISTS Movies (
    movie_id INT PRIMARY KEY AUTO_INCREMENT,
    movie_name VARCHAR(100) NOT NULL,
    genre VARCHAR(50),
    language VARCHAR(30),
    duration INT,
    release_date DATE
);


-- 2. THEATRES TABLE

CREATE TABLE IF NOT EXISTS Theatres (
    theatre_id INT PRIMARY KEY AUTO_INCREMENT,
    theatre_name VARCHAR(100) NOT NULL,
    location VARCHAR(100) NOT NULL
);


-- 3. SHOWS TABLE

CREATE TABLE IF NOT EXISTS Shows (
    show_id INT PRIMARY KEY AUTO_INCREMENT,
    movie_id INT,
    theatre_id INT,
    show_date DATE,
    show_time TIME,
    ticket_price DECIMAL(8,2),
    FOREIGN KEY (movie_id) REFERENCES Movies(movie_id),
    FOREIGN KEY (theatre_id) REFERENCES Theatres(theatre_id)
);


-- 4. BOOKINGS TABLE

CREATE TABLE IF NOT EXISTS Bookings (
    booking_id INT PRIMARY KEY AUTO_INCREMENT,
    customer_name VARCHAR(100) NOT NULL,
    customer_email VARCHAR(100) NOT NULL,
    show_id INT,
    seats INT NOT NULL,
    total_amount DECIMAL(8,2),
    booking_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    payment_method VARCHAR(30),
    payment_status VARCHAR(30) DEFAULT 'Pending',
    FOREIGN KEY (show_id) REFERENCES Shows(show_id)
);


-- 5. BOOKING SEATS TABLE

CREATE TABLE IF NOT EXISTS Booking_Seats (
    booking_seat_id INT PRIMARY KEY AUTO_INCREMENT,
    booking_id INT,
    show_id INT,
    seat_number VARCHAR(10),
    FOREIGN KEY (booking_id) REFERENCES Bookings(booking_id),
    FOREIGN KEY (show_id) REFERENCES Shows(show_id)
);


-- 6. ADMINS TABLE

CREATE TABLE IF NOT EXISTS Admins (
    admin_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 7. INSERT THEATRES

INSERT IGNORE INTO Theatres
(theatre_id, theatre_name, location)
VALUES
(1, 'PVR Cinemas', 'Lulu Mall, Trivandrum'),
(2, 'INOX', 'Mall of Travancore, Trivandrum'),
(3, 'Ariesplex', 'Thiruvananthapuram'),
(4, 'Carnival Cinemas', 'Kochi'),
(5, 'Cinepolis', 'Kochi'),
(6, 'PVR Lulu', 'Lulu Mall, Kochi'),
(7, 'New Theatre', 'Thiruvananthapuram'),
(8, 'Kairali Theatre', 'Thiruvananthapuram');


-- 8. INSERT KNOWN MOVIE TITLES
-- Only adds titles that are not already present.

INSERT INTO Movies (movie_name, duration)
SELECT 'Avatar', 162
WHERE NOT EXISTS (
    SELECT 1 FROM Movies WHERE movie_name = 'Avatar'
);

INSERT INTO Movies (movie_name, duration)
SELECT 'Interstellar', 169
WHERE NOT EXISTS (
    SELECT 1 FROM Movies WHERE movie_name = 'Interstellar'
);

INSERT INTO Movies (movie_name, duration)
SELECT 'Manjummel Boys', 135
WHERE NOT EXISTS (
    SELECT 1 FROM Movies WHERE movie_name = 'Manjummel Boys'
);

INSERT INTO Movies (movie_name, duration)
SELECT 'Premalu', 156
WHERE NOT EXISTS (
    SELECT 1 FROM Movies WHERE movie_name = 'Premalu'
);

INSERT INTO Movies (movie_name, duration)
SELECT 'Leo', 164
WHERE NOT EXISTS (
    SELECT 1 FROM Movies WHERE movie_name = 'Leo'
);


-- 9. VIEW ALL MOVIES

SELECT * FROM Movies;


-- 10. VIEW ALL THEATRES

SELECT * FROM Theatres;


-- 11. VIEW ALL SHOWS

SELECT
    s.show_id,
    m.movie_name,
    t.theatre_name,
    t.location,
    s.show_date,
    s.show_time,
    s.ticket_price
FROM Shows s
JOIN Movies m ON s.movie_id = m.movie_id
JOIN Theatres t ON s.theatre_id = t.theatre_id;


-- 12. VIEW ALL BOOKINGS

SELECT * FROM Bookings;


-- 13. COUNT RECORDS

SELECT COUNT(*) AS total_movies FROM Movies;

SELECT COUNT(*) AS total_theatres FROM Theatres;

SELECT COUNT(*) AS total_shows FROM Shows;

SELECT COUNT(*) AS total_bookings FROM Bookings;


-- 14. CHECK DUPLICATE SEATS

SELECT
    show_id,
    seat_number,
    COUNT(*) AS duplicate_count
FROM Booking_Seats
GROUP BY show_id, seat_number
HAVING COUNT(*) > 1;



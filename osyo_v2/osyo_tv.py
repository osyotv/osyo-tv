"""
OSYO TV - Professional Cinema Platform
pip install fastapi uvicorn python-multipart
python osyo_tv.py
http://localhost:8000
"""

from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import sqlite3
import hashlib
import secrets
import uvicorn
import os

app = FastAPI(title="OSYO TV")
sessions = {}
TELEGRAM = "https://t.me/invesstor_uz"

# Static files for logo
os.makedirs("static", exist_ok=True)

def get_db():
    conn = sqlite3.connect("osyo_tv.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    # Drop old tables to refresh
    c.execute("DROP TABLE IF EXISTS movies")
    c.execute("DROP TABLE IF EXISTS categories")
    
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        is_admin INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    
    c.execute("""CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        slug TEXT UNIQUE NOT NULL,
        icon TEXT DEFAULT '🎬'
    )""")
    
    c.execute("""CREATE TABLE IF NOT EXISTS movies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        slug TEXT UNIQUE NOT NULL,
        description TEXT,
        poster TEXT,
        video_url TEXT,
        year INTEGER,
        duration INTEGER,
        country TEXT,
        quality TEXT DEFAULT 'HD',
        imdb_rating REAL DEFAULT 0,
        category_id INTEGER,
        views INTEGER DEFAULT 0,
        is_featured INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    
    c.execute("""CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        movie_id INTEGER,
        content TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    
    c.execute("""CREATE TABLE IF NOT EXISTS favorites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        movie_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, movie_id)
    )""")
    
    # Categories
    categories = [
        ("Tarjima kinolar", "tarjima", "🎬"),
        ("Hind kinolari", "hind", "🇮🇳"),
        ("Seriallar", "serial", "📺"),
        ("Multfilmlar", "mult", "🎨"),
        ("Komediya", "komediya", "😂"),
        ("Jangari", "jangari", "💥"),
    ]
    for name, slug, icon in categories:
        c.execute("INSERT OR IGNORE INTO categories (name, slug, icon) VALUES (?, ?, ?)", (name, slug, icon))
    
    # 25+ Movies
    movies = [
        # Tarjima kinolar (category 1)
        ("Avatar 3: Olov va Kul", "avatar-3", "Pandora sayyorasida yangi sarguzasht. Jeyк Salli oilasi bilan yangi qabilaga qo'shiladi.", 
         "https://m.media-amazon.com/images/M/MV5BYjhiNjBlODctY2ZiOC00YjVlLWFlNzAtNTVhNzM1YjI1NzMxXkEyXkFqcGdeQXVyMjQxNTE1MDA@._V1_.jpg",
         "https://www.youtube.com/embed/d9MyW72ELq0", 2025, 180, "AQSH", "4K", 8.5, 1, 1),
         
        ("Oppenheimer", "oppenheimer", "Atom bombasini yaratgan olim Robert Oppenheimer haqida biografik drama. Oscar g'olibi.",
         "https://m.media-amazon.com/images/M/MV5BMDBmYTZjNjUtN2M1MS00MTQ2LTk2ODgtNzc2M2QyZGE5NTVjXkEyXkFqcGdeQXVyNzAwMjU2MTY@._V1_.jpg",
         "https://www.youtube.com/embed/uYPbbksJxIg", 2023, 180, "AQSH", "HD", 8.9, 1, 1),
         
        ("Dune: Ikkinchi qism", "dune-2", "Pol Atreydes Fremenlar bilan birlashib, o'z oilasini yo'q qilganlardan qasos oladi.",
         "https://m.media-amazon.com/images/M/MV5BN2QyZGU4ZDctOWMzMy00NTc5LThlOGQtODhmNDI1NmY5YzAwXkEyXkFqcGdeQXVyMDM2NDM2MQ@@._V1_.jpg",
         "https://www.youtube.com/embed/Way9Dexny3w", 2024, 166, "AQSH", "4K", 8.8, 1, 1),
         
        ("Spider-Man: No Way Home", "spider-man", "Piter Parker ko'p olam bilan bog'liq muammolarga duch keladi. 3 ta Spider-Man!",
         "https://m.media-amazon.com/images/M/MV5BZWMyYzFjYTYtNTRjYi00OGExLWE2YzgtOGRmYjAxZTU3NzBiXkEyXkFqcGdeQXVyMzQ0MzA0NTM@._V1_.jpg",
         "https://www.youtube.com/embed/JfVOs4VSpmA", 2021, 148, "AQSH", "HD", 8.2, 1, 0),
         
        ("The Batman", "the-batman", "Yosh Batman Gotham shahrida sirli qotilni qidiradi. Robert Pattinson bosh rolda.",
         "https://m.media-amazon.com/images/M/MV5BM2MyNTAwZGEtNTAxNC00ODVjLTgzZjUtYmU0YjAzNmQyZDEwXkEyXkFqcGdeQXVyNDc2NTg3NzA@._V1_.jpg",
         "https://www.youtube.com/embed/mqqft2x_Aa4", 2022, 176, "AQSH", "HD", 7.8, 1, 0),
         
        ("Top Gun: Maverick", "top-gun-2", "Kapitan Pit Maverick yangi avlod uchuvchilarni o'qitadi. Tom Cruise qaytdi!",
         "https://m.media-amazon.com/images/M/MV5BZWYzOGEwNTgtNWU3NS00ZTQ0LWJkODUtMmVhMjIwMjA1ZmQwXkEyXkFqcGdeQXVyMjkwOTAyMDU@._V1_.jpg",
         "https://www.youtube.com/embed/giXco2jaZ_4", 2022, 130, "AQSH", "HD", 8.3, 1, 0),
         
        ("John Wick 4", "john-wick-4", "Jon Vik butun dunyo bo'ylab o'z dushmanlarini yo'q qiladi. Eng zo'r aksion!",
         "https://m.media-amazon.com/images/M/MV5BMDExZGMyOTMtNDgzYi00OTRmLTlmZjEtMzE0MzI5NzQzYTEyXkEyXkFqcGdeQXVyMjM4NTM5NDY@._V1_.jpg",
         "https://www.youtube.com/embed/qEVUtrk8_B4", 2023, 169, "AQSH", "HD", 7.7, 1, 0),
         
        ("Gladiator 2", "gladiator-2", "Rim gladiatorlari haqida davomiy film. Ridley Scott yangi masterpiece.",
         "https://m.media-amazon.com/images/M/MV5BMTk4NjMxMjc2NV5BMl5BanBnXkFtZTcwMTc0OTY0Mg@@._V1_.jpg",
         "https://www.youtube.com/embed/4rgYUipGJNo", 2024, 155, "AQSH", "4K", 8.1, 1, 0),
         
        ("Interstellar", "interstellar", "Kosmosda yangi uy qidirish. Christopher Nolan'ning eng yaxshi filmi.",
         "https://m.media-amazon.com/images/M/MV5BZjdkOTU3MDktN2IxOS00OGEyLWFmMjktY2FiMmZkNWIyODZiXkEyXkFqcGdeQXVyMTMxODk2OTU@._V1_.jpg",
         "https://www.youtube.com/embed/zSWdZVtXT7E", 2014, 169, "AQSH", "HD", 8.7, 1, 0),
         
        ("Inception", "inception", "Tush ichida tush. Aql o'yinlari haqida eng ajoyib film.",
         "https://m.media-amazon.com/images/M/MV5BMjAxMzY3NjcxNF5BMl5BanBnXkFtZTcwNTI5OTM0Mw@@._V1_.jpg",
         "https://www.youtube.com/embed/YoHD9XEInc0", 2010, 148, "AQSH", "HD", 8.8, 1, 0),
         
        # Hind kinolari (category 2)
        ("RRR", "rrr", "Ikki inqilobchi qahramon - Alluri Sitarama Raju va Komaram Bheem. Oscar nomzodi!",
         "https://m.media-amazon.com/images/M/MV5BODUwNDNjYzctODUxNy00ZTA2LWIyYTEtMDc5Y2E5ZjBmNTMzXkEyXkFqcGdeQXVyODE5NzE3OTE@._V1_.jpg",
         "https://www.youtube.com/embed/f_vbAtFSEc0", 2022, 187, "Hindiston", "HD", 7.8, 2, 1),
         
        ("Pathaan", "pathaan", "Hindistonning eng xavfli josusi. Shah Rukh Khan qaytdi!",
         "https://m.media-amazon.com/images/M/MV5BM2QzM2JiNTMtYjU4Ny00MDZkLTk3MmUtYTRjMzVkZGMwMzZiXkEyXkFqcGdeQXVyMTUzNTgzNzM0._V1_.jpg",
         "https://www.youtube.com/embed/vqu4z34wENw", 2023, 146, "Hindiston", "HD", 6.8, 2, 0),
         
        ("KGF Chapter 2", "kgf-2", "Rocky Bhai imperiyasini kengaytiradi. Eng kuchli Hind filmi!",
         "https://m.media-amazon.com/images/M/MV5BMjMxODI2NDM1Nl5BMl5BanBnXkFtZTgwMDk0OTMwMjE@._V1_.jpg",
         "https://www.youtube.com/embed/JKa05nyUmuQ", 2022, 168, "Hindiston", "HD", 8.4, 2, 0),
         
        ("Jawan", "jawan", "Shah Rukh Khan yangi aksion filmi. Hindiston rekordchisi!",
         "https://m.media-amazon.com/images/M/MV5BMGQ2YjhhYmQtOTI2Yy00ZTU3LTk3Y2ItYWY5MmViZmJkMjgwXkEyXkFqcGdeQXVyMTU0ODI1NTA2._V1_.jpg",
         "https://www.youtube.com/embed/z5nskA_LCQA", 2023, 170, "Hindiston", "HD", 7.1, 2, 0),
         
        ("Pushpa 2", "pushpa-2", "Pushpa Raj smuggling imperiyasini himoya qiladi. Allu Arjun!",
         "https://m.media-amazon.com/images/M/MV5BNDYxNjI1Mjg0MF5BMl5BanBnXkFtZTgwMDk0OTMwMjE@._V1_.jpg",
         "https://www.youtube.com/embed/Q1NKMPhP8PY", 2024, 180, "Hindiston", "HD", 8.2, 2, 0),
         
        ("Animal", "animal", "Ota va o'g'il o'rtasidagi murakkab munosabatlar. Ranbir Kapoor!",
         "https://m.media-amazon.com/images/M/MV5BNGViZWZmM2EtNGYzZi00ZDAyLTk2Y2QtZjNkMWI4NDBlYjkyXkEyXkFqcGdeQXVyMTY1NDY4NTIw._V1_.jpg",
         "https://www.youtube.com/embed/Ry1YKBTE6w8", 2023, 201, "Hindiston", "HD", 6.5, 2, 0),
         
        # Seriallar (category 3)
        ("Wednesday", "wednesday", "Wednesday Addams Nevermore Academy'da sirli qotilliklarni tekshiradi. Jenna Ortega!",
         "https://m.media-amazon.com/images/M/MV5BM2ZmMjEyZmYtOGM4YS00YTNhLWE3ZDMtNzQxM2RhNjBlODIyXkEyXkFqcGdeQXVyMTUzMTg2ODkz._V1_.jpg",
         "https://www.youtube.com/embed/Di310WS8zLk", 2022, 45, "AQSH", "HD", 8.1, 3, 1),
         
        ("Squid Game", "squid-game", "456 ishtirokchi o'lik o'yinlarda 45.6 milliard won uchun kurashadi.",
         "https://m.media-amazon.com/images/M/MV5BYWE3MDVkN2EtNjQ5MS00ZDQ4LTliNzYtMjc2YWMzMDEwMTA3XkEyXkFqcGdeQXVyMTEzMTI1Mjk3._V1_.jpg",
         "https://www.youtube.com/embed/oqxAJKy0ii4", 2021, 55, "Koreya", "HD", 8.0, 3, 0),
         
        ("The Last of Us", "last-of-us", "Pandemiyadan keyin omon qolganlar haqida. PlayStation o'yinidan!",
         "https://m.media-amazon.com/images/M/MV5BZGUzYTI3M2EtZmM0Yy00NGUyLWI4ODEtN2Q3ZGJlYzhhZjU3XkEyXkFqcGdeQXVyNTM0OTY1OQ@@._V1_.jpg",
         "https://www.youtube.com/embed/uLtkt8BonwM", 2023, 50, "AQSH", "HD", 8.8, 3, 0),
         
        ("House of the Dragon", "house-dragon", "Game of Thrones oldingi voqealari. Targaryenlar urushlari!",
         "https://m.media-amazon.com/images/M/MV5BZjBiOGIyY2YtOTA3OC00YzY1LThkYjktMGRkYTNhNTExY2I2XkEyXkFqcGdeQXVyMTEyMjM2NDc2._V1_.jpg",
         "https://www.youtube.com/embed/DotnJ7tTA34", 2022, 60, "AQSH", "HD", 8.4, 3, 0),
         
        ("Breaking Bad", "breaking-bad", "Kimyo o'qituvchisi narkotik ishlab chiqaruvchiga aylanadi. Eng zo'r serial!",
         "https://m.media-amazon.com/images/M/MV5BYmQ4YWMxYjUtNjZmYi00MDQ1LWFjMjMtNjA5ZDdiYjdiODU5XkEyXkFqcGdeQXVyMTMzNDExODE5._V1_.jpg",
         "https://www.youtube.com/embed/HhesaQXLuRY", 2008, 47, "AQSH", "HD", 9.5, 3, 0),
         
        # Multfilmlar (category 4)
        ("Moana 2", "moana-2", "Moana yangi sarguzashtga chiqadi va yangi do'stlar topadi. Disney!",
         "https://lumiere-a.akamaihd.net/v1/images/p_moana2_1376_8fc717b5.jpeg",
         "https://www.youtube.com/embed/hDZ7y8RP5HE", 2024, 100, "AQSH", "HD", 7.5, 4, 1),
         
        ("Inside Out 2", "inside-out-2", "Riley yoshlik davriga o'tadi va yangi his-tuyg'ular paydo bo'ladi. Pixar!",
         "https://m.media-amazon.com/images/M/MV5BYTc1MDQ3NjAtODcxMy00NmZlLTgwZDgtMTlhNGE4NTQ5OTk4XkEyXkFqcGdeQXVyMDM2NDM2MQ@@._V1_.jpg",
         "https://www.youtube.com/embed/LEjhY15eCx0", 2024, 96, "AQSH", "HD", 8.2, 4, 0),
         
        ("Spider-Man: Across the Spider-Verse", "spider-verse-2", "Miles Morales ko'p olam bo'ylab sayohat qiladi. Eng chiroyli animatsiya!",
         "https://m.media-amazon.com/images/M/MV5BMzI0NmVkMjEtYmY4MS00ZDMxLTlkZmEtMzU4MDQxYTMzMjU2XkEyXkFqcGdeQXVyMzQ0MzA0NTM@._V1_.jpg",
         "https://www.youtube.com/embed/cqGjhVJWtEg", 2023, 140, "AQSH", "HD", 8.6, 4, 0),
         
        ("Kung Fu Panda 4", "kung-fu-panda-4", "Po yangi sarguzashtda! DreamWorks yangi filmi.",
         "https://m.media-amazon.com/images/M/MV5BODI3NjA2NGMtNjA2MC00ODM0LWFkNjktMTZhYjVkOTRiMGU2XkEyXkFqcGdeQXVyMTkxNjUyNQ@@._V1_.jpg",
         "https://www.youtube.com/embed/_inKs4eeHiI", 2024, 94, "AQSH", "HD", 6.8, 4, 0),
         
        ("Shrek", "shrek", "Yashil dev va uning do'stlari haqida klassik multfilm. DreamWorks!",
         "https://m.media-amazon.com/images/M/MV5BOGZhM2FhNTItODAzNi00YjA0LWEyN2UtNjJlYWQzYzU1MDg5L2ltYWdlL2ltYWdlXkEyXkFqcGdeQXVyMTQxNzMzNDI@._V1_.jpg",
         "https://www.youtube.com/embed/CwXOrWvPBPk", 2001, 90, "AQSH", "HD", 7.9, 4, 0),
    ]
    
    for m in movies:
        c.execute("""INSERT OR IGNORE INTO movies 
            (title, slug, description, poster, video_url, year, duration, country, quality, imdb_rating, category_id, is_featured)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", m)
    
    # Admin
    admin_pass = hashlib.sha256("admin123".encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO users (username, email, password, is_admin) VALUES (?, ?, ?, ?)",
              ("admin", "admin@osyo.tv", admin_pass, 1))
    
    conn.commit()
    conn.close()

init_db()

# Logo SVG (embedded)
LOGO_SVG = '''<svg viewBox="0 0 200 50" xmlns="http://www.w3.org/2000/svg">
  <text x="0" y="38" font-family="Arial Black, sans-serif" font-size="40" font-weight="900">
    <tspan fill="#ffffff">OSYO</tspan>
  </text>
  <g transform="translate(135, 5)">
    <circle cx="20" cy="25" r="18" fill="#e50914"/>
    <rect x="10" y="18" width="20" height="14" rx="2" fill="#e50914" stroke="#fff" stroke-width="2"/>
    <line x1="15" y1="8" x2="12" y2="2" stroke="#e50914" stroke-width="3" stroke-linecap="round"/>
    <line x1="25" y1="8" x2="28" y2="2" stroke="#e50914" stroke-width="3" stroke-linecap="round"/>
    <circle cx="12" cy="2" r="2" fill="#e50914"/>
    <circle cx="28" cy="2" r="2" fill="#e50914"/>
    <text x="12" y="30" font-family="Arial" font-size="12" fill="#fff" font-style="italic">tv</text>
  </g>
</svg>'''

CSS = """
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Segoe UI',Arial,sans-serif;background:#0a0a0a;color:#fff;min-height:100vh}
a{color:inherit;text-decoration:none;transition:0.3s}
img{max-width:100%}
.container{max-width:1400px;margin:0 auto;padding:0 20px}
.header{background:rgba(0,0,0,0.95);position:fixed;top:0;left:0;right:0;z-index:1000;padding:15px 0;backdrop-filter:blur(10px)}
.nav{display:flex;align-items:center;justify-content:space-between}
.logo{height:40px;display:flex;align-items:center}
.logo svg{height:40px;width:auto}
.logo-text{font-size:1.8rem;font-weight:900;display:flex;align-items:center}
.logo-text span{color:#fff}
.logo-text .tv{background:#e50914;color:#fff;padding:2px 8px;border-radius:5px;margin-left:5px;font-size:1.2rem}
.nav-links{display:flex;gap:25px;list-style:none}
.nav-links a{padding:8px 15px;border-radius:8px}
.nav-links a:hover{background:rgba(229,9,20,0.2);color:#e50914}
.nav-right{display:flex;gap:12px;align-items:center}
.btn{padding:10px 22px;border-radius:25px;font-weight:600;cursor:pointer;border:none;transition:0.3s;display:inline-flex;align-items:center;gap:8px;font-size:0.9rem}
.btn-primary{background:linear-gradient(135deg,#e50914,#ff6b00);color:#fff}
.btn-primary:hover{transform:translateY(-2px);box-shadow:0 10px 30px rgba(229,9,20,0.4)}
.btn-outline{background:transparent;border:2px solid rgba(255,255,255,0.2);color:#fff}
.btn-outline:hover{border-color:#e50914}
.btn-telegram{background:linear-gradient(135deg,#0088cc,#00a8e8);color:#fff}
.btn-success{background:linear-gradient(135deg,#00c853,#00e676);color:#fff}
.btn-danger{background:linear-gradient(135deg,#ff1744,#f44336);color:#fff}
.btn-sm{padding:8px 16px;font-size:0.85rem}
.btn-lg{padding:14px 32px;font-size:1rem}
.hero{height:90vh;background-size:cover;background-position:center;position:relative;display:flex;align-items:center}
.hero-overlay{position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,0.98) 0%,rgba(0,0,0,0.3) 100%)}
.hero-content{position:relative;z-index:1;max-width:650px}
.hero-badge{display:inline-block;background:#e50914;padding:8px 20px;border-radius:30px;font-size:0.85rem;font-weight:600;margin-bottom:20px}
.hero-title{font-size:3.5rem;font-weight:800;line-height:1.1;margin-bottom:20px}
.hero-meta{display:flex;gap:25px;margin-bottom:20px;color:#ccc}
.hero-desc{color:#bbb;font-size:1.1rem;line-height:1.8;margin-bottom:30px}
.hero-buttons{display:flex;gap:15px;flex-wrap:wrap}
.section{padding:60px 0}
.section-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:30px}
.section-title{font-size:1.5rem;font-weight:700}
.see-all{color:#e50914;font-weight:600}
.movies-grid{display:grid;grid-template-columns:repeat(6,1fr);gap:20px}
.movie-card{border-radius:12px;overflow:hidden;background:#141414;transition:0.3s}
.movie-card:hover{transform:translateY(-10px);box-shadow:0 20px 40px rgba(0,0,0,0.5)}
.movie-poster{aspect-ratio:2/3;overflow:hidden;position:relative}
.movie-poster img{width:100%;height:100%;object-fit:cover;transition:0.3s}
.movie-card:hover .movie-poster img{transform:scale(1.1)}
.movie-overlay{position:absolute;inset:0;background:rgba(0,0,0,0.7);display:flex;align-items:center;justify-content:center;opacity:0;transition:0.3s}
.movie-card:hover .movie-overlay{opacity:1}
.play-btn{width:60px;height:60px;background:#e50914;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:1.5rem}
.movie-quality{position:absolute;top:10px;right:10px;background:#ffb800;color:#000;padding:4px 10px;border-radius:5px;font-size:0.7rem;font-weight:700}
.movie-info{padding:12px}
.movie-title{font-size:0.9rem;font-weight:600;margin-bottom:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.movie-meta{display:flex;gap:12px;font-size:0.8rem;color:#666}
.movie-meta .rating{color:#ffb800}
.movie-hero{min-height:85vh;background-size:cover;background-position:center;position:relative;padding-top:100px}
.movie-detail{display:grid;grid-template-columns:350px 1fr;gap:50px;position:relative;z-index:1;padding:50px 0}
.poster-large{border-radius:20px;overflow:hidden;box-shadow:0 25px 80px rgba(0,0,0,0.6)}
.detail-title{font-size:2.8rem;font-weight:800;margin-bottom:20px}
.detail-meta{display:flex;flex-wrap:wrap;gap:15px;margin-bottom:25px}
.meta-item{display:flex;align-items:center;gap:8px;color:#999;background:rgba(255,255,255,0.05);padding:8px 15px;border-radius:20px;font-size:0.9rem}
.meta-item.rating{color:#ffb800;font-weight:700}
.detail-desc{color:#bbb;line-height:1.9;margin-bottom:30px}
.actions{display:flex;gap:15px;flex-wrap:wrap}
.video-container{margin-top:30px;border-radius:15px;overflow:hidden;background:#000}
.video-container iframe{width:100%;aspect-ratio:16/9;border:none}
.comments{margin-top:60px;padding:40px;background:#141414;border-radius:20px}
.comment-form textarea{width:100%;background:#1a1a1a;border:2px solid #333;border-radius:15px;padding:18px;color:#fff;font-size:1rem;min-height:120px;resize:vertical;margin-bottom:15px;font-family:inherit}
.comment-form textarea:focus{outline:none;border-color:#e50914}
.comment-item{display:flex;gap:20px;padding:25px 0;border-bottom:1px solid #222}
.comment-avatar{width:50px;height:50px;border-radius:50%;background:linear-gradient(135deg,#e50914,#ff6b00);display:flex;align-items:center;justify-content:center;font-size:1.2rem;flex-shrink:0}
.auth-page{min-height:100vh;display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#1a1a2e 0%,#0a0a0a 100%);padding:20px}
.auth-card{background:#141414;border-radius:25px;padding:50px;width:100%;max-width:450px}
.auth-logo{text-align:center;margin-bottom:30px}
.auth-logo svg{height:50px}
.form-group{margin-bottom:22px}
.form-group label{display:block;margin-bottom:10px;color:#999}
.form-group input,.form-group select,.form-group textarea{width:100%;background:#1a1a1a;border:2px solid #333;border-radius:12px;padding:15px 18px;color:#fff;font-size:1rem}
.form-group input:focus{outline:none;border-color:#e50914}
.auth-switch{text-align:center;margin-top:25px;color:#666}
.auth-switch a{color:#e50914;font-weight:600}
.alert{padding:15px 20px;border-radius:12px;margin-bottom:25px}
.alert-error{background:rgba(229,9,20,0.15);border:1px solid #e50914;color:#ff6b6b}
.admin-header{background:linear-gradient(135deg,#1a1a2e,#2d1f3d);padding:30px;border-radius:20px;margin-bottom:30px}
.admin-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;margin-top:25px}
.stat-card{background:rgba(255,255,255,0.05);padding:25px;border-radius:15px;text-align:center}
.stat-number{font-size:2.5rem;font-weight:800;color:#e50914}
.stat-label{color:#999;margin-top:5px}
.admin-table{width:100%;border-collapse:collapse;background:#141414;border-radius:15px;overflow:hidden}
.admin-table th,.admin-table td{padding:15px;text-align:left;border-bottom:1px solid #222}
.admin-table th{background:#1a1a1a;color:#999}
.admin-table img{width:50px;height:75px;object-fit:cover;border-radius:5px}
.footer{background:#0d0d0d;padding:60px 0 30px;margin-top:80px;border-top:1px solid #1a1a1a}
.footer-grid{display:grid;grid-template-columns:2fr repeat(3,1fr);gap:50px;margin-bottom:50px}
.footer-logo svg{height:40px}
.footer-about p{color:#666;margin-top:20px;line-height:1.8}
.footer h4{margin-bottom:25px}
.footer ul{list-style:none}
.footer li{margin-bottom:15px}
.footer a{color:#666}
.footer a:hover{color:#e50914}
.footer-bottom{text-align:center;padding-top:30px;border-top:1px solid #1a1a1a;color:#444}
.page-header{padding-top:120px;margin-bottom:40px}
.page-title{font-size:2.2rem;font-weight:700}
@media(max-width:1200px){.movies-grid{grid-template-columns:repeat(4,1fr)}.admin-stats{grid-template-columns:repeat(2,1fr)}}
@media(max-width:992px){.movies-grid{grid-template-columns:repeat(3,1fr)}.nav-links{display:none}.movie-detail{grid-template-columns:1fr}.hero-title{font-size:2.5rem}}
@media(max-width:768px){.movies-grid{grid-template-columns:repeat(2,1fr);gap:15px}.hero-title{font-size:2rem}.footer-grid{grid-template-columns:1fr}}
</style>
"""

def get_user(request: Request):
    token = request.cookies.get("token")
    if token and token in sessions:
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE id = ?", (sessions[token],))
        user = c.fetchone()
        conn.close()
        return dict(user) if user else None
    return None

def movie_card(movie):
    m = dict(movie)
    return '''
    <article class="movie-card">
        <a href="/movie/{slug}" class="movie-poster">
            <img src="{poster}" alt="{title}" loading="lazy">
            <div class="movie-overlay"><span class="play-btn">▶</span></div>
            <span class="movie-quality">{quality}</span>
        </a>
        <div class="movie-info">
            <h3 class="movie-title">{title}</h3>
            <div class="movie-meta">
                <span>{year}</span>
                <span class="rating">⭐ {rating}</span>
            </div>
        </div>
    </article>
    '''.format(slug=m['slug'], poster=m['poster'], title=m['title'], quality=m['quality'], year=m['year'], rating=m['imdb_rating'])

LOGO_HTML = '''<a href="/" class="logo"><div class="logo-text"><span>OSYO</span><span class="tv">tv</span></div></a>'''

def page_html(content, title="OSYO TV", user=None):
    if user:
        user_btns = '''
            <a href="/favorites" class="btn btn-outline btn-sm">❤️</a>
            <a href="/profile" class="btn btn-outline btn-sm">👤 {}</a>
            {}
            <a href="/logout" class="btn btn-outline btn-sm">🚪</a>
        '''.format(user['username'], '<a href="/admin" class="btn btn-success btn-sm">⚙️</a>' if user.get('is_admin') else '')
    else:
        user_btns = '''
            <a href="{}" class="btn btn-telegram btn-sm" target="_blank">💬 Dasturchi</a>
            <a href="/login" class="btn btn-outline btn-sm">Kirish</a>
            <a href="/register" class="btn btn-primary btn-sm">Royxatdan otish</a>
        '''.format(TELEGRAM)
    
    return '''<!DOCTYPE html>
<html lang="uz">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>📺</text></svg>">
    {css}
</head>
<body>
    <header class="header">
        <div class="container">
            <nav class="nav">
                {logo}
                <ul class="nav-links">
                    <li><a href="/">🏠 Bosh sahifa</a></li>
                    <li><a href="/category/tarjima">🎬 Kinolar</a></li>
                    <li><a href="/category/serial">📺 Seriallar</a></li>
                    <li><a href="/category/hind">🇮🇳 Hind</a></li>
                    <li><a href="/search">🔍 Qidirish</a></li>
                </ul>
                <div class="nav-right">{user_btns}</div>
            </nav>
        </div>
    </header>
    {content}
    <footer class="footer">
        <div class="container">
            <div class="footer-grid">
                <div class="footer-about">
                    <div class="footer-logo">{logo}</div>
                    <p>Ozbekistondagi eng yaxshi onlayn kinoteatr. Eng yangi filmlar!</p>
                </div>
                <div>
                    <h4>Kategoriyalar</h4>
                    <ul>
                        <li><a href="/category/tarjima">Tarjima kinolar</a></li>
                        <li><a href="/category/hind">Hind kinolari</a></li>
                        <li><a href="/category/serial">Seriallar</a></li>
                        <li><a href="/category/mult">Multfilmlar</a></li>
                    </ul>
                </div>
                <div>
                    <h4>Foydali</h4>
                    <ul>
                        <li><a href="/search">Qidirish</a></li>
                        <li><a href="{telegram}">Telegram</a></li>
                    </ul>
                </div>
                <div>
                    <h4>Aloqa</h4>
                    <ul>
                        <li><a href="{telegram}" target="_blank">💬 @invesstor_uz</a></li>
                    </ul>
                </div>
            </div>
            <div class="footer-bottom">
                <p>© 2024-2025 <strong>OSYO TV</strong> | <a href="{telegram}" style="color:#e50914;">@invesstor_uz</a></p>
            </div>
        </div>
    </footer>
</body>
</html>'''.format(title=title, css=CSS, logo=LOGO_HTML, user_btns=user_btns, content=content, telegram=TELEGRAM)


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    user = get_user(request)
    conn = get_db()
    c = conn.cursor()
    
    c.execute("SELECT * FROM movies WHERE is_featured = 1 ORDER BY RANDOM() LIMIT 1")
    featured = c.fetchone()
    if not featured:
        c.execute("SELECT * FROM movies ORDER BY imdb_rating DESC LIMIT 1")
        featured = c.fetchone()
    featured = dict(featured) if featured else None
    
    c.execute("SELECT * FROM categories")
    categories = [dict(row) for row in c.fetchall()]
    
    sections = ""
    for cat in categories:
        c.execute("SELECT * FROM movies WHERE category_id = ? ORDER BY created_at DESC LIMIT 6", (cat['id'],))
        movies = c.fetchall()
        if movies:
            cards = "".join([movie_card(m) for m in movies])
            sections += '''
            <section class="section">
                <div class="container">
                    <div class="section-header">
                        <h2 class="section-title">{icon} {name}</h2>
                        <a href="/category/{slug}" class="see-all">Hammasi →</a>
                    </div>
                    <div class="movies-grid">{cards}</div>
                </div>
            </section>
            '''.format(icon=cat['icon'], name=cat['name'], slug=cat['slug'], cards=cards)
    conn.close()
    
    hero = ""
    if featured:
        hero = '''
        <section class="hero" style="background-image: url('{poster}')">
            <div class="hero-overlay"></div>
            <div class="container">
                <div class="hero-content">
                    <span class="hero-badge">⭐ TOP FILM</span>
                    <h1 class="hero-title">{title}</h1>
                    <div class="hero-meta">
                        <span>📅 {year}</span>
                        <span>⏱ {duration} daq</span>
                        <span>⭐ {rating}/10</span>
                        <span>🌍 {country}</span>
                    </div>
                    <p class="hero-desc">{desc}</p>
                    <div class="hero-buttons">
                        <a href="/movie/{slug}" class="btn btn-primary btn-lg">▶ Tomosha qilish</a>
                        <a href="{telegram}" class="btn btn-telegram btn-lg" target="_blank">💬 Dasturchi</a>
                    </div>
                </div>
            </div>
        </section>
        '''.format(poster=featured['poster'], title=featured['title'], year=featured['year'],
                   duration=featured['duration'], rating=featured['imdb_rating'], country=featured['country'],
                   desc=featured['description'][:150] + "..." if featured['description'] else "", 
                   slug=featured['slug'], telegram=TELEGRAM)
    
    return page_html(hero + sections, "OSYO TV - Onlayn Kinoteatr", user)


@app.get("/movie/{slug}", response_class=HTMLResponse)
async def movie_page(request: Request, slug: str):
    user = get_user(request)
    conn = get_db()
    c = conn.cursor()
    
    c.execute("SELECT * FROM movies WHERE slug = ?", (slug,))
    movie = c.fetchone()
    if not movie:
        conn.close()
        raise HTTPException(status_code=404)
    movie = dict(movie)
    
    c.execute("UPDATE movies SET views = views + 1 WHERE slug = ?", (slug,))
    conn.commit()
    
    is_fav = False
    if user:
        c.execute("SELECT id FROM favorites WHERE user_id = ? AND movie_id = ?", (user['id'], movie['id']))
        is_fav = c.fetchone() is not None
    
    c.execute("""SELECT c.*, u.username FROM comments c JOIN users u ON c.user_id = u.id 
                 WHERE c.movie_id = ? ORDER BY c.created_at DESC""", (movie['id'],))
    comments = [dict(row) for row in c.fetchall()]
    
    c.execute("SELECT * FROM movies WHERE category_id = ? AND id != ? LIMIT 6", (movie['category_id'], movie['id']))
    related = c.fetchall()
    conn.close()
    
    comments_html = ""
    for cm in comments:
        comments_html += '<div class="comment-item"><div class="comment-avatar">👤</div><div><strong>{}</strong><p style="color:#666;font-size:0.85rem;margin:5px 0;">{}</p><p style="color:#bbb;">{}</p></div></div>'.format(cm['username'], cm['created_at'][:16], cm['content'])
    if not comments_html:
        comments_html = '<p style="color:#666;">Hali izohlar yoq</p>'
    
    related_html = "".join([movie_card(m) for m in related]) if related else ""
    
    video_html = '<div class="video-container"><iframe src="{}" allowfullscreen></iframe></div>'.format(movie['video_url']) if movie.get('video_url') else ''
    
    fav_btn = ''
    if user:
        if is_fav:
            fav_btn = '<a href="/toggle-favorite/{}" class="btn btn-danger">❤️ Olib tashlash</a>'.format(movie['id'])
        else:
            fav_btn = '<a href="/toggle-favorite/{}" class="btn btn-outline">🤍 Sevimlilarga</a>'.format(movie['id'])
    
    comment_form = ''
    if user:
        comment_form = '<form class="comment-form" action="/comment/{}" method="POST"><textarea name="content" placeholder="Izoh yozing..." required></textarea><button type="submit" class="btn btn-primary">📤 Yuborish</button></form>'.format(movie['id'])
    else:
        comment_form = '<p style="color:#666;">Izoh uchun <a href="/login" style="color:#e50914;">kiring</a></p>'
    
    content = '''
    <section class="movie-hero" style="background-image: url('{poster}')">
        <div class="hero-overlay"></div>
        <div class="container">
            <div class="movie-detail">
                <div class="poster-large"><img src="{poster}" alt="{title}"></div>
                <div>
                    <h1 class="detail-title">{title}</h1>
                    <div class="detail-meta">
                        <span class="meta-item">📅 {year}</span>
                        <span class="meta-item">⏱ {duration} daq</span>
                        <span class="meta-item rating">⭐ {rating}/10</span>
                        <span class="meta-item">🌍 {country}</span>
                        <span class="meta-item">📺 {quality}</span>
                        <span class="meta-item">👁 {views}</span>
                    </div>
                    <p class="detail-desc">{desc}</p>
                    <div class="actions">
                        <a href="#video" class="btn btn-primary btn-lg">▶ Tomosha qilish</a>
                        {fav_btn}
                        <a href="{telegram}" class="btn btn-telegram" target="_blank">💬 Dasturchi</a>
                    </div>
                    {video_html}
                </div>
            </div>
        </div>
    </section>
    <section class="section" id="video">
        <div class="container">
            <div class="comments">
                <h2 style="margin-bottom:25px;">💬 Izohlar ({count})</h2>
                {comment_form}
                {comments_html}
            </div>
        </div>
    </section>
    '''.format(poster=movie['poster'], title=movie['title'], year=movie['year'], duration=movie['duration'],
               rating=movie['imdb_rating'], country=movie['country'], quality=movie['quality'], views=movie['views'],
               desc=movie['description'] or "", fav_btn=fav_btn, video_html=video_html, telegram=TELEGRAM,
               count=len(comments), comment_form=comment_form, comments_html=comments_html)
    
    if related_html:
        content += '<section class="section"><div class="container"><h2 class="section-title">🎬 Oxshash kinolar</h2><div class="movies-grid" style="margin-top:25px;">{}</div></div></section>'.format(related_html)
    
    return page_html(content, movie['title'] + " - OSYO TV", user)


@app.get("/category/{slug}", response_class=HTMLResponse)
async def category_page(request: Request, slug: str):
    user = get_user(request)
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM categories WHERE slug = ?", (slug,))
    cat = c.fetchone()
    if not cat:
        conn.close()
        raise HTTPException(404)
    cat = dict(cat)
    c.execute("SELECT * FROM movies WHERE category_id = ? ORDER BY created_at DESC", (cat['id'],))
    movies = c.fetchall()
    conn.close()
    cards = "".join([movie_card(m) for m in movies]) if movies else '<p style="color:#666;">Kinolar yoq</p>'
    content = '<div class="page-header"><div class="container"><h1 class="page-title">{} {}</h1></div></div><section class="section" style="padding-top:0;"><div class="container"><div class="movies-grid">{}</div></div></section>'.format(cat['icon'], cat['name'], cards)
    return page_html(content, cat['name'] + " - OSYO TV", user)


@app.get("/search", response_class=HTMLResponse)
async def search_page(request: Request, q: str = ""):
    user = get_user(request)
    cards = ""
    info = ""
    if q:
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT * FROM movies WHERE title LIKE ? ORDER BY views DESC", ("%" + q + "%",))
        movies = c.fetchall()
        conn.close()
        cards = "".join([movie_card(m) for m in movies]) if movies else '<p style="color:#666;">Topilmadi</p>'
        info = '<p style="color:#999;margin-bottom:30px;">{} ta natija</p>'.format(len(movies))
    content = '''<div class="page-header" style="min-height:80vh;"><div class="container">
        <h1 class="page-title" style="margin-bottom:30px;">🔍 Qidirish</h1>
        <form style="display:flex;gap:15px;margin-bottom:40px;" action="/search" method="GET">
            <input type="text" name="q" value="{}" placeholder="Kino nomi..." style="flex:1;background:#141414;border:2px solid #333;border-radius:15px;padding:18px 25px;color:#fff;font-size:1rem;" autofocus>
            <button type="submit" class="btn btn-primary btn-lg">🔍</button>
        </form>{}<div class="movies-grid">{}</div></div></div>'''.format(q, info, cards)
    return page_html(content, "Qidirish - OSYO TV", user)


@app.get("/favorites", response_class=HTMLResponse)
async def favorites_page(request: Request):
    user = get_user(request)
    if not user:
        return RedirectResponse("/login", status_code=302)
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT m.* FROM movies m JOIN favorites f ON m.id = f.movie_id WHERE f.user_id = ?", (user['id'],))
    movies = c.fetchall()
    conn.close()
    if movies:
        cards = "".join([movie_card(m) for m in movies])
        content = '<div class="page-header"><div class="container"><h1 class="page-title">❤️ Sevimlilar</h1></div></div><section class="section" style="padding-top:0;"><div class="container"><div class="movies-grid">{}</div></div></section>'.format(cards)
    else:
        content = '<div class="page-header"><div class="container" style="text-align:center;padding:100px 20px;"><h2>❤️ Bosh</h2><p style="color:#666;margin:20px 0;">Sevimli kinolar yoq</p><a href="/" class="btn btn-primary">🎬 Kinolar</a></div></div>'
    return page_html(content, "Sevimlilar - OSYO TV", user)


@app.get("/toggle-favorite/{movie_id}")
async def toggle_fav(request: Request, movie_id: int):
    user = get_user(request)
    if not user:
        return RedirectResponse("/login", status_code=302)
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id FROM favorites WHERE user_id = ? AND movie_id = ?", (user['id'], movie_id))
    if c.fetchone():
        c.execute("DELETE FROM favorites WHERE user_id = ? AND movie_id = ?", (user['id'], movie_id))
    else:
        c.execute("INSERT INTO favorites (user_id, movie_id) VALUES (?, ?)", (user['id'], movie_id))
    conn.commit()
    c.execute("SELECT slug FROM movies WHERE id = ?", (movie_id,))
    movie = c.fetchone()
    conn.close()
    return RedirectResponse("/movie/" + movie['slug'], status_code=302)


@app.get("/login", response_class=HTMLResponse)
async def login_page(error: str = ""):
    alert = '<div class="alert alert-error">❌ {}</div>'.format(error) if error else ''
    return '''<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>Kirish</title>{css}</head>
<body><div class="auth-page"><div class="auth-card">
<div class="auth-logo">{logo}</div>
<h2 style="text-align:center;color:#999;margin-bottom:30px;">Tizimga kirish</h2>{alert}
<form action="/api/login" method="POST">
<div class="form-group"><label>👤 Username</label><input type="text" name="username" required></div>
<div class="form-group"><label>🔒 Parol</label><input type="password" name="password" required></div>
<button type="submit" class="btn btn-primary" style="width:100%;padding:16px;">Kirish</button>
</form>
<p class="auth-switch">Hisobingiz yoqmi? <a href="/register">Royxatdan otish</a></p>
<p style="text-align:center;margin-top:20px;"><a href="{telegram}" class="btn btn-telegram btn-sm" target="_blank">💬 Dasturchi</a></p>
</div></div></body></html>'''.format(css=CSS, logo=LOGO_HTML, alert=alert, telegram=TELEGRAM)


@app.get("/register", response_class=HTMLResponse)
async def register_page(error: str = ""):
    alert = '<div class="alert alert-error">❌ {}</div>'.format(error) if error else ''
    return '''<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>Royxat</title>{css}</head>
<body><div class="auth-page"><div class="auth-card">
<div class="auth-logo">{logo}</div>
<h2 style="text-align:center;color:#999;margin-bottom:30px;">Yangi hisob</h2>{alert}
<form action="/api/register" method="POST">
<div class="form-group"><label>👤 Username</label><input type="text" name="username" required></div>
<div class="form-group"><label>📧 Email</label><input type="email" name="email" required></div>
<div class="form-group"><label>🔒 Parol</label><input type="password" name="password" required minlength="6"></div>
<button type="submit" class="btn btn-primary" style="width:100%;padding:16px;">Royxatdan otish</button>
</form>
<p class="auth-switch">Hisobingiz bormi? <a href="/login">Kirish</a></p>
<p style="text-align:center;margin-top:20px;"><a href="{telegram}" class="btn btn-telegram btn-sm" target="_blank">💬 Dasturchi</a></p>
</div></div></body></html>'''.format(css=CSS, logo=LOGO_HTML, alert=alert, telegram=TELEGRAM)


@app.post("/api/login")
async def api_login(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    c = conn.cursor()
    pwd = hashlib.sha256(password.encode()).hexdigest()
    c.execute("SELECT * FROM users WHERE (username = ? OR email = ?) AND password = ?", (username, username, pwd))
    user = c.fetchone()
    conn.close()
    if not user:
        return RedirectResponse("/login?error=Xato", status_code=302)
    token = secrets.token_hex(32)
    sessions[token] = user['id']
    resp = RedirectResponse("/", status_code=302)
    resp.set_cookie("token", token, max_age=86400*30)
    return resp


@app.post("/api/register")
async def api_register(username: str = Form(...), email: str = Form(...), password: str = Form(...)):
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id FROM users WHERE username = ? OR email = ?", (username, email))
    if c.fetchone():
        conn.close()
        return RedirectResponse("/register?error=Band", status_code=302)
    pwd = hashlib.sha256(password.encode()).hexdigest()
    c.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)", (username, email, pwd))
    conn.commit()
    uid = c.lastrowid
    conn.close()
    token = secrets.token_hex(32)
    sessions[token] = uid
    resp = RedirectResponse("/", status_code=302)
    resp.set_cookie("token", token, max_age=86400*30)
    return resp


@app.get("/logout")
async def logout(request: Request):
    token = request.cookies.get("token")
    if token and token in sessions:
        del sessions[token]
    resp = RedirectResponse("/", status_code=302)
    resp.delete_cookie("token")
    return resp


@app.post("/comment/{movie_id}")
async def add_comment(request: Request, movie_id: int, content: str = Form(...)):
    token = request.cookies.get("token")
    if not token or token not in sessions:
        return RedirectResponse("/login", status_code=302)
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO comments (user_id, movie_id, content) VALUES (?, ?, ?)", (sessions[token], movie_id, content))
    conn.commit()
    c.execute("SELECT slug FROM movies WHERE id = ?", (movie_id,))
    movie = c.fetchone()
    conn.close()
    return RedirectResponse("/movie/" + movie['slug'], status_code=302)


@app.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request):
    user = get_user(request)
    if not user:
        return RedirectResponse("/login", status_code=302)
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM favorites WHERE user_id = ?", (user['id'],))
    fav = c.fetchone()[0]
    conn.close()
    admin_btn = '<a href="/admin" class="btn btn-success">⚙️ Admin</a>' if user.get('is_admin') else ''
    content = '''<div class="page-header"><div class="container"><h1 class="page-title">👤 Profil</h1></div></div>
    <section class="section" style="padding-top:0;"><div class="container">
    <div style="background:#141414;border-radius:20px;padding:40px;max-width:500px;">
    <div style="display:flex;align-items:center;gap:20px;margin-bottom:30px;">
    <div style="width:80px;height:80px;background:linear-gradient(135deg,#e50914,#ff6b00);border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:2.5rem;">👤</div>
    <div><h2>{}</h2><p style="color:#666;">{}</p></div></div>
    <p style="color:#999;margin-bottom:20px;">❤️ {} ta sevimli kino</p>
    <div style="display:flex;gap:15px;flex-wrap:wrap;">
    <a href="/favorites" class="btn btn-outline">❤️ Sevimlilar</a>{}
    <a href="/logout" class="btn btn-danger">🚪 Chiqish</a></div></div></div></section>'''.format(user['username'], user['email'], fav, admin_btn)
    return page_html(content, "Profil - OSYO TV", user)


# ADMIN
@app.get("/admin", response_class=HTMLResponse)
async def admin_panel(request: Request):
    user = get_user(request)
    if not user or not user.get('is_admin'):
        return RedirectResponse("/login", status_code=302)
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM movies")
    m = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM users")
    u = c.fetchone()[0]
    c.execute("SELECT SUM(views) FROM movies")
    v = c.fetchone()[0] or 0
    c.execute("SELECT * FROM movies ORDER BY created_at DESC")
    movies = [dict(row) for row in c.fetchall()]
    conn.close()
    rows = ""
    for mov in movies:
        rows += '<tr><td><img src="{}"></td><td>{}</td><td>{}</td><td>⭐{}</td><td><a href="/admin/edit/{}" class="btn btn-outline btn-sm">✏️</a> <a href="/admin/delete/{}" class="btn btn-danger btn-sm">🗑</a></td></tr>'.format(mov['poster'], mov['title'], mov['year'], mov['imdb_rating'], mov['id'], mov['id'])
    content = '''<div class="page-header"><div class="container">
    <div class="admin-header"><h1 style="font-size:2rem;">⚙️ Admin Panel</h1>
    <div class="admin-stats">
    <div class="stat-card"><div class="stat-number">{}</div><div class="stat-label">Kinolar</div></div>
    <div class="stat-card"><div class="stat-number">{}</div><div class="stat-label">Users</div></div>
    <div class="stat-card"><div class="stat-number">{}</div><div class="stat-label">Korishlar</div></div>
    </div></div></div></div>
    <section class="section" style="padding-top:0;"><div class="container">
    <div style="display:flex;justify-content:space-between;margin-bottom:25px;">
    <h2>🎬 Kinolar</h2><a href="/admin/add" class="btn btn-primary">➕ Yangi</a></div>
    <table class="admin-table"><thead><tr><th>Poster</th><th>Nomi</th><th>Yil</th><th>Reyting</th><th>Amallar</th></tr></thead>
    <tbody>{}</tbody></table></div></section>'''.format(m, u, v, rows)
    return page_html(content, "Admin - OSYO TV", user)


@app.get("/admin/add", response_class=HTMLResponse)
async def admin_add_page(request: Request):
    user = get_user(request)
    if not user or not user.get('is_admin'):
        return RedirectResponse("/login", status_code=302)
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM categories")
    cats = [dict(row) for row in c.fetchall()]
    conn.close()
    opts = "".join(['<option value="{}">{}</option>'.format(c['id'], c['name']) for c in cats])
    content = '''<div class="page-header"><div class="container"><h1 class="page-title">➕ Yangi kino</h1></div></div>
    <section class="section" style="padding-top:0;"><div class="container">
    <div style="background:#141414;border-radius:20px;padding:40px;max-width:700px;">
    <form action="/admin/add" method="POST">
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
    <div class="form-group"><label>Nomi</label><input type="text" name="title" required></div>
    <div class="form-group"><label>Slug</label><input type="text" name="slug" required></div>
    <div class="form-group"><label>Yil</label><input type="number" name="year" required></div>
    <div class="form-group"><label>Davomiylik</label><input type="number" name="duration"></div>
    <div class="form-group"><label>Mamlakat</label><input type="text" name="country"></div>
    <div class="form-group"><label>Sifat</label><select name="quality"><option>HD</option><option>4K</option></select></div>
    <div class="form-group"><label>IMDb</label><input type="number" step="0.1" name="imdb_rating"></div>
    <div class="form-group"><label>Kategoriya</label><select name="category_id">{}</select></div>
    </div>
    <div class="form-group"><label>Poster URL</label><input type="url" name="poster" required></div>
    <div class="form-group"><label>Video URL</label><input type="url" name="video_url"></div>
    <div class="form-group"><label>Tavsif</label><textarea name="description" rows="3" style="width:100%;background:#1a1a1a;border:2px solid #333;border-radius:12px;padding:15px;color:#fff;"></textarea></div>
    <div class="form-group"><label><input type="checkbox" name="is_featured" value="1"> ⭐ Featured</label></div>
    <button type="submit" class="btn btn-primary btn-lg">💾 Saqlash</button>
    <a href="/admin" class="btn btn-outline btn-lg">← Bekor</a>
    </form></div></div></section>'''.format(opts)
    return page_html(content, "Kino qoshish", user)


@app.post("/admin/add")
async def admin_add(request: Request, title: str = Form(...), slug: str = Form(...), year: int = Form(...),
                    duration: int = Form(0), country: str = Form(""), quality: str = Form("HD"),
                    imdb_rating: float = Form(0), category_id: int = Form(...), poster: str = Form(...),
                    video_url: str = Form(""), description: str = Form(""), is_featured: int = Form(0)):
    user = get_user(request)
    if not user or not user.get('is_admin'):
        return RedirectResponse("/login", status_code=302)
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO movies (title,slug,year,duration,country,quality,imdb_rating,category_id,poster,video_url,description,is_featured) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
              (title, slug, year, duration, country, quality, imdb_rating, category_id, poster, video_url, description, is_featured))
    conn.commit()
    conn.close()
    return RedirectResponse("/admin", status_code=302)


@app.get("/admin/edit/{movie_id}", response_class=HTMLResponse)
async def admin_edit_page(request: Request, movie_id: int):
    user = get_user(request)
    if not user or not user.get('is_admin'):
        return RedirectResponse("/login", status_code=302)
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM movies WHERE id = ?", (movie_id,))
    m = c.fetchone()
    if not m:
        conn.close()
        raise HTTPException(404)
    m = dict(m)
    c.execute("SELECT * FROM categories")
    cats = [dict(row) for row in c.fetchall()]
    conn.close()
    opts = "".join(['<option value="{}" {}>{}</option>'.format(c['id'], 'selected' if c['id']==m['category_id'] else '', c['name']) for c in cats])
    checked = 'checked' if m.get('is_featured') else ''
    content = '''<div class="page-header"><div class="container"><h1 class="page-title">✏️ Tahrirlash</h1></div></div>
    <section class="section" style="padding-top:0;"><div class="container">
    <div style="background:#141414;border-radius:20px;padding:40px;max-width:700px;">
    <form action="/admin/edit/{}" method="POST">
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
    <div class="form-group"><label>Nomi</label><input type="text" name="title" value="{}" required></div>
    <div class="form-group"><label>Slug</label><input type="text" name="slug" value="{}" required></div>
    <div class="form-group"><label>Yil</label><input type="number" name="year" value="{}" required></div>
    <div class="form-group"><label>Davomiylik</label><input type="number" name="duration" value="{}"></div>
    <div class="form-group"><label>Mamlakat</label><input type="text" name="country" value="{}"></div>
    <div class="form-group"><label>Sifat</label><select name="quality"><option {}>HD</option><option {}>4K</option></select></div>
    <div class="form-group"><label>IMDb</label><input type="number" step="0.1" name="imdb_rating" value="{}"></div>
    <div class="form-group"><label>Kategoriya</label><select name="category_id">{}</select></div>
    </div>
    <div class="form-group"><label>Poster</label><input type="url" name="poster" value="{}" required></div>
    <div class="form-group"><label>Video</label><input type="url" name="video_url" value="{}"></div>
    <div class="form-group"><label>Tavsif</label><textarea name="description" rows="3" style="width:100%;background:#1a1a1a;border:2px solid #333;border-radius:12px;padding:15px;color:#fff;">{}</textarea></div>
    <div class="form-group"><label><input type="checkbox" name="is_featured" value="1" {}> ⭐ Featured</label></div>
    <button type="submit" class="btn btn-primary btn-lg">💾 Saqlash</button>
    <a href="/admin" class="btn btn-outline btn-lg">← Bekor</a>
    </form></div></div></section>'''.format(m['id'], m['title'], m['slug'], m['year'], m['duration'] or '', m['country'] or '',
        'selected' if m['quality']=='HD' else '', 'selected' if m['quality']=='4K' else '', m['imdb_rating'], opts, m['poster'], m['video_url'] or '', m['description'] or '', checked)
    return page_html(content, "Tahrirlash", user)


@app.post("/admin/edit/{movie_id}")
async def admin_edit(request: Request, movie_id: int, title: str = Form(...), slug: str = Form(...),
                     year: int = Form(...), duration: int = Form(0), country: str = Form(""),
                     quality: str = Form("HD"), imdb_rating: float = Form(0), category_id: int = Form(...),
                     poster: str = Form(...), video_url: str = Form(""), description: str = Form(""),
                     is_featured: int = Form(0)):
    user = get_user(request)
    if not user or not user.get('is_admin'):
        return RedirectResponse("/login", status_code=302)
    conn = get_db()
    c = conn.cursor()
    c.execute("UPDATE movies SET title=?,slug=?,year=?,duration=?,country=?,quality=?,imdb_rating=?,category_id=?,poster=?,video_url=?,description=?,is_featured=? WHERE id=?",
              (title, slug, year, duration, country, quality, imdb_rating, category_id, poster, video_url, description, is_featured, movie_id))
    conn.commit()
    conn.close()
    return RedirectResponse("/admin", status_code=302)


@app.get("/admin/delete/{movie_id}")
async def admin_delete(request: Request, movie_id: int):
    user = get_user(request)
    if not user or not user.get('is_admin'):
        return RedirectResponse("/login", status_code=302)
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM movies WHERE id = ?", (movie_id,))
    conn.commit()
    conn.close()
    return RedirectResponse("/admin", status_code=302)


if __name__ == "__main__":
    print("\n" + "="*50)
    print("📺 OSYO TV ISHGA TUSHDI!")
    print("="*50)
    print("🌐 http://localhost:8000")
    print("👤 Admin: admin / admin123")
    print("💬 @invesstor_uz")
    print("🎬 25+ kinolar!")
    print("="*50 + "\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)

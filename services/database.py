import psycopg2
import psycopg2.extras
import psycopg2.pool
from config import DATABASE_URL

_pool = None
_cache = {"timetable": None, "notes": None}

def get_pool():
    global _pool
    if _pool is None:
        _pool = psycopg2.pool.SimpleConnectionPool(0, 4, DATABASE_URL)
    return _pool

def get_conn():
    conn = get_pool().getconn()
    # Set statement timeout so queries don't hang forever
    cur = conn.cursor()
    cur.execute("SET statement_timeout = '30s'")
    cur.close()
    return conn

def put_conn(conn):
    get_pool().putconn(conn)

def exec_query(query, params=None, fetch=False, row_factory=None):
    conn = get_conn()
    cur = conn.cursor(cursor_factory=row_factory)
    try:
        cur.execute(query, params or ())
        if fetch:
            result = cur.fetchall()
        else:
            conn.commit()
            result = cur.rowcount
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        put_conn(conn)
    return result

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS timetable (
            day TEXT NOT NULL,
            time_slot TEXT NOT NULL,
            activity TEXT DEFAULT '',
            PRIMARY KEY (day, time_slot)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS location (
            id SERIAL PRIMARY KEY,
            lat DOUBLE PRECISION NOT NULL,
            lon DOUBLE PRECISION NOT NULL,
            updated_at TIMESTAMP DEFAULT NOW()
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id SERIAL PRIMARY KEY,
            day TEXT NOT NULL,
            note_date TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS bot_status (
            id SERIAL PRIMARY KEY,
            message TEXT NOT NULL DEFAULT 'Captain is busy now!',
            updated_at TIMESTAMP DEFAULT NOW()
        )
    """)
    cur.execute("SELECT COUNT(*) FROM bot_status")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO bot_status (id, message) VALUES (1, 'Captain is busy now!')")
    conn.commit()
    cur.close()
    put_conn(conn)

def _sort_key(slot):
    hour = slot.strip().split(":")[0]
    try:
        h = int(hour)
        if h < 7:
            h += 12
        return h
    except ValueError:
        return 99

def invalidate_cache(key=None):
    if key:
        _cache[key] = None
    else:
        _cache["timetable"] = None
        _cache["notes"] = None

def get_timetable():
    data = get_timetable_rows()
    if data is None:
        return []
    days, slots, entries = data
    result = []
    for day in days:
        for slot in slots:
            key = (day, slot)
            if key in entries:
                result.append({"day": day, "time_slot": slot, "activity": entries[key]})
    return result

def get_timetable_rows():
    if _cache["timetable"] is not None:
        return _cache["timetable"]
    conn = get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT DISTINCT day FROM timetable ORDER BY day")
    days = [r["day"] for r in cur.fetchall()]
    if not days:
        cur.close()
        put_conn(conn)
        return [], [], {}
    cur.execute("SELECT DISTINCT time_slot FROM timetable")
    slots = sorted([r["time_slot"] for r in cur.fetchall()], key=_sort_key)
    cur.execute("SELECT day, time_slot, activity FROM timetable")
    entries = {}
    for r in cur.fetchall():
        entries[(r["day"], r["time_slot"])] = r["activity"]
    cur.close()
    put_conn(conn)
    _cache["timetable"] = (days, slots, entries)
    return days, slots, entries

def update_timetable_cell(day, time_slot, activity):
    exec_query(
        "INSERT INTO timetable (day, time_slot, activity) VALUES (%s, %s, %s) "
        "ON CONFLICT (day, time_slot) DO UPDATE SET activity = %s",
        (day, time_slot, activity, activity)
    )
    invalidate_cache("timetable")

def replace_timetable(rows):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM timetable")
    count = 0
    for day, time_slot, activity in rows:
        cur.execute(
            "INSERT INTO timetable (day, time_slot, activity) VALUES (%s, %s, %s)",
            (day, time_slot, activity)
        )
        count += 1
    conn.commit()
    cur.close()
    put_conn(conn)
    invalidate_cache("timetable")
    return count

def add_note(day, note_date, content):
    exec_query(
        "INSERT INTO notes (day, note_date, content) VALUES (%s, %s, %s)",
        (day, note_date, content)
    )
    invalidate_cache("notes")

def get_notes():
    if _cache["notes"] is not None:
        return _cache["notes"]
    rows = exec_query(
        "SELECT id, day, note_date, content, created_at FROM notes ORDER BY created_at DESC",
        fetch=True,
        row_factory=psycopg2.extras.DictCursor
    )
    _cache["notes"] = rows
    return rows

def update_note(note_id, content):
    result = exec_query("UPDATE notes SET content = %s WHERE id = %s", (content, note_id)) > 0
    if result:
        invalidate_cache("notes")
    return result

def delete_note(note_id):
    result = exec_query("DELETE FROM notes WHERE id = %s", (note_id,)) > 0
    if result:
        invalidate_cache("notes")
    return result

def get_location():
    rows = exec_query(
        "SELECT lat, lon FROM location ORDER BY updated_at DESC LIMIT 1",
        fetch=True,
        row_factory=psycopg2.extras.DictCursor
    )
    if rows:
        return rows[0]["lat"], rows[0]["lon"]
    return 18.9742276, 96.4177209

def save_location(lat, lon):
    exec_query("INSERT INTO location (lat, lon) VALUES (%s, %s)", (lat, lon))

def get_status():
    rows = exec_query(
        "SELECT message FROM bot_status ORDER BY updated_at DESC LIMIT 1",
        fetch=True,
        row_factory=psycopg2.extras.DictCursor
    )
    if rows:
        return rows[0]["message"]
    return "Captain is busy now!"

def set_status(message):
    exec_query(
        "INSERT INTO bot_status (id, message, updated_at) VALUES (1, %s, NOW()) "
        "ON CONFLICT (id) DO UPDATE SET message = %s, updated_at = NOW()",
        (message, message)
    )

def is_status_free():
    status = get_status().lower()
    return "free" in status

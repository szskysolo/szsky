import sqlite3
import os
import csv
import json
from datetime import datetime
from io import StringIO
from http.server import BaseHTTPRequestHandler

# Database path - use Vercel's /tmp for writable storage
DATABASE = os.environ.get('DATABASE_PATH', '/tmp/schedules.db')


def get_db():
    """Get a database connection."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database and create tables if they don't exist."""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            date TEXT NOT NULL,
            time_start TEXT NOT NULL,
            case_number TEXT,
            meeting TEXT,
            note_taker TEXT,
            room_number TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


# Initialize DB on import
init_db()


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        """Handle GET requests - Fetch schedules or export CSV."""
        if self.path.startswith('/api/schedules/export'):
            return self.export_csv()
        elif self.path.startswith('/api/schedules'):
            return self.get_schedules()
        else:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'Not found'}).encode())

    def do_POST(self):
        """Handle POST requests - Create schedule."""
        if self.path.startswith('/api/schedules'):
            return self.create_schedule()
        else:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'Not found'}).encode())

    def do_PUT(self):
        """Handle PUT requests - Update schedule."""
        if '/api/schedules/' in self.path:
            schedule_id = int(self.path.split('/')[-1])
            return self.update_schedule(schedule_id)
        else:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'Not found'}).encode())

    def do_DELETE(self):
        """Handle DELETE requests - Delete schedule."""
        if '/api/schedules/' in self.path:
            schedule_id = int(self.path.split('/')[-1])
            return self.delete_schedule(schedule_id)
        else:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'Not found'}).encode())

    def get_schedules(self):
        """Get all schedules, optionally filtered by date range."""
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        date_from = params.get('date_from', [None])[0]
        date_to = params.get('date_to', [None])[0]

        conn = get_db()
        cursor = conn.cursor()

        if date_from and date_to:
            cursor.execute('SELECT * FROM schedules WHERE date BETWEEN ? AND ? ORDER BY date, time_start', (date_from, date_to))
        elif date_from:
            cursor.execute('SELECT * FROM schedules WHERE date >= ? ORDER BY date, time_start', (date_from,))
        elif date_to:
            cursor.execute('SELECT * FROM schedules WHERE date <= ? ORDER BY date, time_start', (date_to,))
        else:
            cursor.execute('SELECT * FROM schedules ORDER BY date, time_start')

        schedules = [dict(row) for row in cursor.fetchall()]
        conn.close()

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(schedules).encode())

    def create_schedule(self):
        """Create a new schedule entry."""
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        data = json.loads(body)

        required_fields = ['name', 'date', 'time_start']
        for field in required_fields:
            if field not in data or not data[field]:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({'error': f'Missing required field: {field}'}).encode())
                return

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO schedules (name, date, time_start, case_number, meeting, note_taker, room_number) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (data['name'], data['date'], data['time_start'], data.get('case_number', ''), data.get('meeting', ''), data.get('note_taker', ''), data.get('room_number', ''))
        )
        conn.commit()
        schedule_id = cursor.lastrowid
        conn.close()

        self.send_response(201)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps({'id': schedule_id, 'message': 'Schedule created successfully'}).encode())

    def update_schedule(self, schedule_id):
        """Update an existing schedule entry."""
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        data = json.loads(body)

        required_fields = ['name', 'date', 'time_start']
        for field in required_fields:
            if field not in data or not data[field]:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({'error': f'Missing required field: {field}'}).encode())
                return

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE schedules SET name = ?, date = ?, time_start = ?, case_number = ?, meeting = ?, note_taker = ?, room_number = ? WHERE id = ?',
            (data['name'], data['date'], data['time_start'], data.get('case_number', ''), data.get('meeting', ''), data.get('note_taker', ''), data.get('room_number', ''), schedule_id)
        )
        conn.commit()
        affected_rows = cursor.rowcount
        conn.close()

        if affected_rows == 0:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'Schedule not found'}).encode())
            return

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps({'message': 'Schedule updated successfully'}).encode())

    def delete_schedule(self, schedule_id):
        """Delete a schedule entry."""
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM schedules WHERE id = ?', (schedule_id,))
        conn.commit()
        affected_rows = cursor.rowcount
        conn.close()

        if affected_rows == 0:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'Schedule not found'}).encode())
            return

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps({'message': 'Schedule deleted successfully'}).encode())

    def export_csv(self):
        """Export schedules as CSV file."""
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        date_from = params.get('date_from', [None])[0]
        date_to = params.get('date_to', [None])[0]

        conn = get_db()
        cursor = conn.cursor()

        if date_from and date_to:
            cursor.execute('SELECT * FROM schedules WHERE date BETWEEN ? AND ? ORDER BY date, time_start', (date_from, date_to))
        elif date_from:
            cursor.execute('SELECT * FROM schedules WHERE date >= ? ORDER BY date, time_start', (date_from,))
        elif date_to:
            cursor.execute('SELECT * FROM schedules WHERE date <= ? ORDER BY date, time_start', (date_to,))
        else:
            cursor.execute('SELECT * FROM schedules ORDER BY date, time_start')

        schedules = [dict(row) for row in cursor.fetchall()]
        conn.close()

        # Create CSV with UTF-8 BOM for Khmer support
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(['ឈ្មោះមន្រ្តីសម្រុះសម្រួល', 'កាលបរិច្ឆេទ', 'ម៉ោងចាប់ផ្តើម', 'លេខសំណុំរឿង', 'កិច្ចប្រជុំ', 'អ្នកកត់ត្រា', 'លេខបន្ទប់'])
        for s in schedules:
            writer.writerow([s['name'], s['date'], s['time_start'], s.get('case_number', ''), s.get('meeting', ''), s.get('note_taker', ''), s.get('room_number', '')])

        csv_content = '\ufeff' + output.getvalue()

        self.send_response(200)
        self.send_header('Content-Type', 'text/csv; charset=utf-8-sig')
        self.send_header('Content-Disposition', f'attachment; filename="schedules_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(csv_content.encode('utf-8'))

    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

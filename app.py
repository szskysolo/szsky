from flask import Flask, request, jsonify, render_template, make_response
import sqlite3
import os
import csv
from datetime import datetime
from io import StringIO, BytesIO

app = Flask(__name__)

# Use environment variable for database path (for cloud deployment)
DATABASE = os.environ.get('DATABASE_PATH', 'schedules.db')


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


def get_db():
    """Get a database connection."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


@app.route('/')
def index():
    """Serve the main page."""
    return render_template('index.html')


@app.route('/api/schedules', methods=['GET'])
def get_schedules():
    """Get all schedules, optionally filtered by date range."""
    date_from = request.args.get('date_from', None)
    date_to = request.args.get('date_to', None)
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
    return jsonify(schedules)


@app.route('/api/schedules/export', methods=['GET'])
def export_schedules():
    """Export schedules as CSV file, optionally filtered by date range."""
    date_from = request.args.get('date_from', None)
    date_to = request.args.get('date_to', None)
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

    # Create CSV with UTF-8 BOM for Excel Khmer support
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['ឈ្មោះមន្រ្តីសម្រុះសម្រួល', 'កាលបរិច្ឆេទ', 'ម៉ោងចាប់ផ្តើម', 'លេខសំណុំរឿង', 'កិច្ចប្រជុំ', 'អ្នកកត់ត្រា', 'លេខបន្ទប់'])
    for s in schedules:
        writer.writerow([s['name'], s['date'], s['time_start'], s.get('case_number', ''), s.get('meeting', ''), s.get('note_taker', ''), s.get('room_number', '')])

    # Add UTF-8 BOM and encode
    csv_content = '\ufeff' + output.getvalue()
    
    response = make_response(csv_content.encode('utf-8'))
    response.headers['Content-Type'] = 'text/csv; charset=utf-8-sig'
    response.headers['Content-Disposition'] = f'attachment; filename="schedules_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    return response


@app.route('/api/schedules', methods=['POST'])
def create_schedule():
    """Create a new schedule entry."""
    data = request.json
    required_fields = ['name', 'date', 'time_start']
    
    for field in required_fields:
        if field not in data or not data[field]:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO schedules (name, date, time_start, case_number, meeting, note_taker, room_number) VALUES (?, ?, ?, ?, ?, ?, ?)',
        (data['name'], data['date'], data['time_start'], data.get('case_number', ''), data.get('meeting', ''), data.get('note_taker', ''), data.get('room_number', ''))
    )
    conn.commit()
    schedule_id = cursor.lastrowid
    conn.close()
    
    return jsonify({'id': schedule_id, 'message': 'Schedule created successfully'}), 201


@app.route('/api/schedules/<int:schedule_id>', methods=['PUT'])
def update_schedule(schedule_id):
    """Update an existing schedule entry."""
    data = request.json
    required_fields = ['name', 'date', 'time_start']
    
    for field in required_fields:
        if field not in data or not data[field]:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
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
        return jsonify({'error': 'Schedule not found'}), 404
    
    return jsonify({'message': 'Schedule updated successfully'})


@app.route('/api/schedules/<int:schedule_id>', methods=['DELETE'])
def delete_schedule(schedule_id):
    """Delete a schedule entry."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM schedules WHERE id = ?', (schedule_id,))
    conn.commit()
    affected_rows = cursor.rowcount
    conn.close()
    
    if affected_rows == 0:
        return jsonify({'error': 'Schedule not found'}), 404
    
    return jsonify({'message': 'Schedule deleted successfully'})


if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)

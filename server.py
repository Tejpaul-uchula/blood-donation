import http.server
import socketserver
import json
import sqlite3
import os
from urllib.parse import urlparse, parse_qs

PORT = 8080
DB_FILE = 'bloodcare.db'

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS donors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS receivers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            required_blood_group TEXT NOT NULL,
            urgency TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

class APRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed_path = urlparse(self.path)
        if parsed_path.path == '/api/donors':
            self.handle_get_donors()
        elif parsed_path.path == '/api/receivers':
            self.handle_get_receivers()
        else:
            # Fallback to serve static files
            super().do_GET()

    def handle_get_donors(self):
        try:
            conn = sqlite3.connect(DB_FILE)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute('SELECT * FROM donors ORDER BY created_at DESC')
            rows = c.fetchall()
            conn.close()
            
            data = [dict(ix) for ix in rows]
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())
        except Exception as e:
            self.send_error(500, f"Server Error: {str(e)}")

    def handle_get_receivers(self):
        try:
            conn = sqlite3.connect(DB_FILE)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute('SELECT * FROM receivers ORDER BY created_at DESC')
            rows = c.fetchall()
            conn.close()
            
            data = [dict(ix) for ix in rows]
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())
        except Exception as e:
            self.send_error(500, f"Server Error: {str(e)}")

    def do_POST(self):
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/api/donors':
            self.handle_post_donor()
        elif parsed_path.path == '/api/receivers':
            self.handle_post_receiver()
        else:
            self.send_error(404, "Endpoint not found")

    def do_DELETE(self):
        parsed_path = urlparse(self.path)
        query = parse_qs(parsed_path.query)
        record_id = query.get('id', [None])[0]
        
        if not record_id:
            self.send_error(400, "Missing ID")
            return
            
        try:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            if parsed_path.path == '/api/donors':
                c.execute('DELETE FROM donors WHERE id = ?', (record_id,))
            elif parsed_path.path == '/api/receivers':
                c.execute('DELETE FROM receivers WHERE id = ?', (record_id,))
            else:
                self.send_error(404, "Endpoint not found")
                conn.close()
                return
                
            conn.commit()
            conn.close()
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'message': 'Deleted successfully'}).encode())
        except Exception as e:
            self.send_error(500, f"Server Error: {str(e)}")
            
    def handle_post_donor(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute('INSERT INTO donors (full_name, email, phone, blood_group) VALUES (?, ?, ?, ?)',
                      (data.get('fullName'), data.get('email'), data.get('phone'), data.get('bloodGroup')))
            conn.commit()
            conn.close()
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'message': 'Donor registered successfully'}).encode())
        except Exception as e:
            self.send_error(400, f"Bad Request: {str(e)}")

    def handle_post_receiver(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute('INSERT INTO receivers (full_name, email, phone, required_blood_group, urgency) VALUES (?, ?, ?, ?, ?)',
                      (data.get('fullName'), data.get('email'), data.get('phone'), data.get('bloodGroup'), data.get('urgency')))
            conn.commit()
            conn.close()
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'message': 'Receiver registered successfully'}).encode())
        except Exception as e:
            self.send_error(400, f"Bad Request: {str(e)}")

if __name__ == '__main__':
    init_db()
    with socketserver.TCPServer(("", PORT), APRequestHandler) as httpd:
        print(f"Serving at port {PORT}")
        httpd.serve_forever()

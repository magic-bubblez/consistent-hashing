import socket
import sys
import threading


#storage engine
class KV_Store:
    def __init__(self, data):
        self.data = data
        self.lock = threading.Lock()
    def create(self, key, value):   #ugh cant use set as func name
        with self.lock:
            self.data[key] = value 
        return True 
    def get(self, key):
        with self.lock:
            if self.data.get(key):
                return self.data.get(key)
            return "NOT_FOUND"
    def delete(self,key):
        with self.lock:
            if key in self.data:
                del self.data[key]
                return "KEY DELETED"
            return "KEY NOT FOUND"

#the protocol parser
def parse(raw_bytes):
    converted_string = raw_bytes.decode('utf-8').strip()
    tokens = converted_string.split()

    if not tokens:
        return ("ERROR", "Empty Command", None)
    if tokens[0] == "SET" and len(tokens) == 3:
        return ("SET", tokens[1], tokens[2])
    elif tokens[0] in ("GET", "DELETE") and len(tokens) == 2:
        return (tokens[0], tokens[1], None)
    
    return ("ERROR", "Invalid Command", None)

#wiring network socket to parser and storage engine
def wire(conn, store):
    while True:
        x = conn.recv(1024)
        if not x:
            break  
        parsed_bytes = parse(x)
        command = parsed_bytes[0]
        key = parsed_bytes[1]
        
        if command == "SET":
            value = parsed_bytes[2]
            store.create(key, value)
            response = "OK\n"
        elif command == "GET":
            response = f"{store.get(key)}\n"
        elif command == "DELETE":
            response = f"{store.delete(key)}\n"
        else:
            response = f"{key}\n" 
        conn.sendall(response.encode('utf-8'))
        
    conn.close()
if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("ERROR: You must provide a port number.")
        print("Usage: python storage.py <port>")
        sys.exit(1)
        
    port = int(sys.argv[1])
    
    my_store = KV_Store({})
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1) 
    server.bind(('127.0.0.1', port))
    server.listen()
    
    print(f"Storage Node online. Listening on port {port}...")
    
    while True:
        conn, addr = server.accept()
        thread = threading.Thread(target=wire, args=(conn, my_store))
        thread.start()

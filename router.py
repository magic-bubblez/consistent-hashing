#hash ring router

import bisect
import hashlib
import socket
import threading


class Router:
    def __init__(self):
        self.ring = []
        self.nodes = {}    #mapping of IP addresses to hash numbers
    
    def hash_key(self,key):
        byte_string = key.encode('utf-8')
        hashed = hashlib.sha256(byte_string)
        hex_string = hashed.hexdigest()
        ring_position = int(hex_string, 16)
        
        return ring_position 

    def add_node(self, node_list):
        for i in node_list:
            x = self.hash_key(i) 
            self.ring.append(x)
            self.nodes[x] = i 
        self.ring.sort()

    def get_node(self, key):
        if len(self.ring) == 0:
            return None 
        y = self.hash_key(key)
        index = bisect.bisect(self.ring, y)
        if index == len(self.ring):
            index = 0
        hash_value = self.ring[index]
        return self.nodes[hash_value]

def wire(conn, router_instance):
    while True:
        x = conn.recv(1024)
        if not x:
            break 
        new_string = x.decode('utf-8').strip()
        tokens = new_string.split() 
        if len(tokens) < 2:
            conn.sendall(b"ERROR\n")
            continue
        key = tokens[1]
        
        target_ip_port = router_instance.get_node(key)
        ip, port_string = target_ip_port.split(':')
        port = int(port_string)

        node_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        node_socket.connect((ip, port))
        node_socket.sendall(x)
        node_response = node_socket.recv(1024)
        conn.sendall(node_response)
        node_socket.close()

    conn.close()


if __name__ == "__main__":
    my_router = Router()
    my_router.add_node(['127.0.0.1:8081', '127.0.0.1:8082', '127.0.0.1:8083'])

    proxy_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    proxy_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1) 
    proxy_server.bind(('127.0.0.1', 8000))
    proxy_server.listen()

    while True:
        conn, addr = proxy_server.accept()
        thread = threading.Thread(target=wire, args=(conn, my_router))
        thread.start()

import socket, pickle

class Connection:
    def __init__(self, IP):
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.IP = IP
        self.IP = (socket.gethostbyname(socket.gethostname()) if self.IP == "" else self.IP)
        self.port = 55555
        self.dataLimit = 2 ** 25
        self.addr = (self.IP, self.port)
        self.id = self.connect()

    def close(self):
        self.client.close()

    def connect(self):
        try:
            self.client.connect(self.addr)
            return self.client.recv(self.dataLimit).decode()
        except:
            pass

    def send(self, data):
        try:
            self.client.sendall(str.encode(data))
            return self.client.recv(self.dataLimit).decode()
        except:
            pass

    def sendObj(self, obj):
        try:
            self.client.sendall(pickle.dumps(obj))
            data = self.client.recv(self.dataLimit)
            if not data:
                raise ConnectionError("[Connection] No data received from server.")
            return pickle.loads(data)
        except (pickle.PickleError, EOFError) as e:
            print(f"[Connection] Unpickling error: {e}")
            return {}
        except Exception as e:
            print(f"Error: {e}")
            exit()

    def getId(self):
        return self.id
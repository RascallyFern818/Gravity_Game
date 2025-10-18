import socket, threading, pickle, colorsys
from game import Game


class Server:
    def __init__(self):
        self.IP = socket.gethostbyname(socket.gethostname())
        self.port = 55555
        self.dataLimit = 2 ** 25
        self.availableIds = list(range(1, 100))
        self.playerCount = 0
        self.listen = True
        self.gameStarted = False
        self.activePlayers = []
        self.game = Game()
        self.hostId = 1
        self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    def client(self, conn, p):
        conn.send(str.encode(str(p)))
        self.game.addPlayer(p)
        while not self.gameStarted:
            try:
                inputs = pickle.loads(conn.recv(self.dataLimit))
                if "gameStarted" in inputs:
                    if "isHost" in inputs:
                        if inputs["isHost"] and inputs["gameStarted"]:
                            self.game.system.alivePlayers = self.activePlayers
                            cols = self.generatePlayerColours(self.playerCount)
                            for player, col in zip(self.game.system.players.values(), cols):
                                player.colour = col
                            self.gameStarted = True

                conn.send(pickle.dumps({"gameStarted" : self.gameStarted, "playerCount" : self.playerCount}))
            except socket.error as e:
                print(f"{e}\n[Server] Error with recieving data.")
                self.playerCount -= 1

        running = True
        while running:
            try:
                inputs = pickle.loads(conn.recv(self.dataLimit))
                self.game.update(inputs, p)
                conn.send(pickle.dumps(self.game))
            except socket.error as e:
                print(f"{e}\n[Server] Error with recieving data.")
                self.playerCount -= 1
                del self.game.system.players[p]


    def run(self):
        try:
            self.s.bind((self.IP, self.port))
        except socket.error as e:
            print(f"{e}\n[Server] An error occurred, shutting server.")
            return

        self.s.listen(10)
        print("[Server] Waiting for connections")

        while True:
            try:
                conn, addr = self.s.accept()
                print(f"[Server] Connected to: {addr}.")

                self.playerCount += 1
                if self.availableIds:
                    p = self.availableIds.pop(0)
                    self.activePlayers.append(p)
                    threading.Thread(target=self.client, args=(conn, p)).start()
            except:
                break



    def generatePlayerColours(self, n):
        colours = []
        for i in range(n):
            hue = i / n
            rgb = colorsys.hls_to_rgb(hue, 0.5, 1.0)
            rgb = tuple(int(col * 200) for col in rgb)
            colours.append(rgb)
        return colours
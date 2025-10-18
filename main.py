import pygame, socket, threading, time
from connection import Connection
from server import Server
from game import Game

pygame.init()

class Client:
    def __init__(self):
        self.w, self.h = 1000, 1000
        self.textColour = (10, 150, 170)
        self.disp = pygame.display.set_mode((self.w, self.h))
        self.clock = pygame.time.Clock()
        self.game = None
        self.shooting = False
        self.IP = ""
        self.playerId = 0
        self.inputs = {"gameStarted" : False, "isHost" : False, "playerID" : 0, "keys" : [], "shooting" : False, "mousePos" : (0, 0)}
        self.FPS = 120

    def runServer(self):
        server = Server()
        server.run()

    def hostOrJoin(self):
        option = input("Host or Join: \n")
        return option

    def menuScreen(self):
        running = True

        self.disp.fill((0, 10, 15))
        self.drawText(40, "Press H to host to a game", (self.w // 2, self.h // 2 - 25), self.textColour)
        self.drawText(40, "Press C to connect to a game", (self.w // 2, self.h // 2 + 25), self.textColour)

        while running:
            self.clock.tick(self.FPS)
            pygame.display.set_caption(str(round(self.clock.get_fps(), 2)))

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_h:
                        self.inputs["isHost"] = True
                        running = False
                        serverThread = threading.Thread(target=self.runServer)
                        serverThread.daemon = True
                        serverThread.start()
                    if event.key == pygame.K_c:
                        running = False
            pygame.display.update()

    def getIpScreen(self):
        inputtedIp = ""
        if self.inputs["isHost"]:
            self.c = Connection(inputtedIp)
            self.playerId = int(self.c.getId())
            self.IP = socket.gethostbyname(socket.gethostname())
            return

        running = True
        while running:
            self.clock.tick(self.FPS)
            pygame.display.set_caption(str(round(self.clock.get_fps(), 2)))

            self.disp.fill((0, 10, 15))
            self.drawText(50, "Enter IP of Host:", (self.w // 2, self.h // 2 - 30), self.textColour)
            self.drawText(50, (inputtedIp if len(inputtedIp) > 0 else "_____"), (self.w // 2, self.h // 2 + 30), self.textColour)


            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    exit()

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_BACKSPACE:
                        inputtedIp = inputtedIp[:-1]
                    elif event.key == pygame.K_RETURN:
                        try:
                            if inputtedIp == "" and not self.inputs["isHost"]:
                                self.disp.fill((0, 10, 15))
                                self.drawText(60, "Invalid IP", (self.w // 2, self.h // 2), self.textColour)
                                pygame.display.update()
                                time.sleep(0.25)
                                continue

                            self.c = Connection(inputtedIp)
                            self.playerId = int(self.c.getId())
                        except:
                            self.disp.fill((0, 10, 15))
                            self.drawText(60, "Invalid IP", (self.w // 2, self.h // 2), self.textColour)
                            pygame.display.update()
                            time.sleep(0.25)

                    if self.playerId > 1:
                        return
                    elif event.key == pygame.K_SPACE:
                        inputtedIp += " "
                    elif pygame.key.name(event.key).isnumeric() or pygame.key.name(event.key) == ".":
                        inputtedIp += pygame.key.name(event.key)

            self.IP = inputtedIp
            pygame.display.update()

    def lobbyScreen(self):
        running = True
        while running:
            self.clock.tick(self.FPS)
            pygame.display.set_caption(str(round(self.clock.get_fps(), 2)))
            self.disp.fill((0, 10, 15))

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    exit()
                if self.inputs["isHost"] and event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        self.inputs["gameStarted"] = True

            resp = self.c.sendObj(self.inputs)

            self.drawText(28, f"Host: {socket.gethostbyname(socket.gethostname()) if self.inputs["isHost"] else self.IP}", (5, 5),self.textColour, True)
            self.drawText(43, f"Connected as Player {self.playerId}", (self.w // 2, self.h // 2 - 28), self.textColour)
            self.drawText(28, f"Players connected: {resp["playerCount"]}", (5, 35), self.textColour, True)
            self.drawText(43, ("Press Enter to Start" if self.inputs["isHost"] else "Waiting for Host to start"),(self.w // 2, self.h // 2 + 28), self.textColour)

            if resp.get("gameStarted"):
                return

            pygame.display.update()

    def gameScreen(self):
        while True:
            self.clock.tick(120)
            pygame.display.set_caption(str(round(self.clock.get_fps(), 2)))
            self.disp.fill((0, 10, 15))

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    self.shooting = True
                if event.type == pygame.MOUSEBUTTONUP:
                    self.shooting = False

            try:
                self.inputs["keys"] = pygame.key.get_pressed()
                self.inputs["shooting"] = self.shooting
                self.inputs["mousePos"] = pygame.mouse.get_pos()
                self.game = self.c.sendObj(self.inputs)
            except:
                print("[Client] Host Disconnected")
                exit()

            if self.game:
                self.game.draw(self.disp)
                if self.playerId in self.game.system.players:
                    self.drawHealth(self.game.system.players[self.playerId])
                else:
                    pygame.draw.rect(self.disp, (50, 100, 100), pygame.rect.Rect(300, 805, 400, 100), border_radius=50)
                    self.drawText(60, "Spectating", (self.w / 2, 850), (100, 150, 200))

            pygame.display.update()

    def run(self):
        self.menuScreen()
        self.getIpScreen()
        self.lobbyScreen()
        self.gameScreen()

    def drawHealth(self, player):
        health = player.health
        colour = (0, 200, 0)
        if health <= (player.fullHealth * 0.25): colour = (200, 150, 0)
        if health <= (player.fullHealth * 0.1): colour = (200, 0, 0)
        pygame.draw.rect(self.disp, (50, 50, 50), pygame.rect.Rect(350, self.h - 50, self.w - 700, 30))
        pygame.draw.rect(self.disp, colour, pygame.rect.Rect(355, self.h - 45, ((self.w - 710) - (290 * (1 - (health / player.fullHealth)))), 20))

    def drawText(self, size, text, pos, colour, fromCorner = False):
        x, y = pos
        font = pygame.font.Font('font.ttf', size)
        text = font.render(str(text), False, colour)
        textRect = text.get_rect(center=(x, y))
        if not fromCorner: self.disp.blit(text, textRect)
        else: self.disp.blit(text, pos)

client = Client()
client.run()
import math, pygame, random
from pygame import Vector2

class Player:
    def __init__(self, pos : Vector2, system, id, size = 15, colour = (0, 0, 200)):
        self.pos = Vector2(random.randint(200, 800), random.randint(200, 800))
        self.vel = Vector2(0, 0)
        self.mousePos = Vector2(0, 0)
        self.colour = colour
        self.size = size
        self.jumpLimit = 0
        self.shootCooldown = 0
        self.shootFireRate = 30
        self.health, self.fullHealth = 100, 100
        self.currentPlanet, self.lastPlanet = None, None
        self.upDir, self.upTangent = None, None
        self.onPlanet = False
        self.doubleJumping = False
        self.shooting = False
        self.alive = True
        self.id = id
        system.addPlayer(self)

    def draw(self, screen, colour=None):
        if colour:
            pygame.draw.circle(screen, colour, (self.pos[0], self.pos[1]), self.size)
        else:
            pygame.draw.circle(screen, self.colour, (self.pos[0], self.pos[1]), self.size)

    def damage(self, damage):
        if self.health > damage:
            self.health -= damage
        else:
            self.alive = False

    def jump(self):
        if self.currentPlanet and self.jumpLimit <= 60 and self.canJump:
            jumpDir = (self.pos - self.currentPlanet.pos).normalize()
            self.vel += jumpDir
            self.jumpLimit += 1
        if self.onPlanet:
            self.jumpLimit = 0

    def fixCollision(self):
        if self.currentPlanet:
            toCenter = self.pos - self.currentPlanet.pos
            distance = toCenter.length()
            overlap = (self.currentPlanet.size + self.size) - distance
            if overlap > 0:
                norm = toCenter.normalize()
                self.pos += norm * overlap
                radialVel = self.vel.dot(norm)
                self.vel -= norm * radialVel * 0.5

    def alignToPlanet(self):
        if self.currentPlanet:
            gravDir = Vector2(self.pos - self.currentPlanet.pos).normalize()
            self.upDir = gravDir
            self.upTangent = gravDir.rotate(90)


    def move(self, system, inputs):
        keys = inputs["keys"]
        limit = (3 if self.onPlanet else 2)

        lastPos = self.pos

        if self.upDir.length_squared() == 0:
            self.upDir = Vector2(0, -1)
        if self.upTangent.length_squared() == 0:
            self.upTangent = Vector2(1, 0)

        if keys[pygame.K_SPACE] and self.canJump:
            self.jump()
        elif not self.onPlanet:
            self.canJump = False

        multiplier = (0.2 if keys[pygame.K_LSHIFT] else 0.1)

        if keys[pygame.K_s]: self.vel -= self.upDir * multiplier

        if keys[pygame.K_d]:
            self.vel += self.upTangent * multiplier
        if keys[pygame.K_a]:
            self.vel -= self.upTangent * multiplier

        if self.vel.length() > limit:
            self.vel.scale_to_length(limit)

        self.pos += self.vel

        for planet in system.bodies:
            if planet != self.currentPlanet and system.colliding(planet, self):
                self.pos = lastPos
                break

        self.vel *= 0.95

    def distance(self, other):
        return (self.pos - other.pos).length()

    def shoot(self, system):
        if self.shooting:
            if self.shootCooldown == 0:
                self.shootCooldown = self.shootFireRate
                mousePos = self.mousePos
                r = 40
                angle = math.atan2(mousePos[1] - self.pos[1], mousePos[0] - self.pos[0])

                bullets = 1
                for i in range(bullets):
                    if bullets > 1:
                        angleOffset = r * (i - (bullets - 1) / 2) / (bullets - 1)
                    else:
                        angleOffset = 0
                    bulletPos = [self.pos[0] + 30 * math.cos(angle + math.degrees(angleOffset)), self.pos[1] + 30 * math.sin(angle + math.degrees(angleOffset))]
                    system.bullets.append(Bullet(bulletPos, [6, 6], angle + math.degrees(angleOffset)))
            else:
                self.shootCooldown -= 1
        elif self.shootCooldown > 0:
            self.shootCooldown -= 1

    def update(self, inputs, system):
        closest = system.getStrongestPlanet(self)

        if self.lastPlanet != closest:
            self.canJump = False
            self.jumpLimit = 0

        self.lastPlanet = self.currentPlanet
        self.currentPlanet = closest

        if closest:
            self.alignToPlanet()

        self.shooting = inputs["shooting"]
        self.mousePos = inputs["mousePos"]
        self.move(system, inputs)
        self.shoot(system)

class Planet:
    def __init__(self, pos: list, system, gravity, size=120):
        self.pos = Vector2(pos)
        self.vel = Vector2(0, 0)
        self.colour = (random.randint(0, 40), random.randint(180, 240), random.randint(80, 130))
        self.size = size
        self.gravity = gravity

        system.addBody(self)

    def draw(self, screen, colour=None):
        if colour:
            pygame.draw.circle(screen, colour, (self.pos[0], self.pos[1]), self.size)
        else:
            pygame.draw.circle(screen, self.colour, (self.pos[0], self.pos[1]), self.size)

    def distance(self, planet):
        dist = math.sqrt(((planet.pos[0] - self.pos[0]) ** 2) + ((planet.pos[1] - self.pos[1]) ** 2))
        return dist

    def angle(self, planet):
        x1, y1 = self.pos
        x2, y2 = planet.pos
        return math.atan2(y2 - y1, x2 - x1)

    def update(self, screen):
        self.draw(screen)

    def computeGravity(self, player):
        direction = self.pos - player.pos
        distance = max(1, direction.length())
        direction = direction.normalize()
        force = self.gravity / (distance ** 2)
        return direction * force

class Bullet:
    def __init__(self, pos, vel, angle):
        self.pos = Vector2(pos)
        self.vel = Vector2(vel)
        self.angle = angle
        self.radius = 6
        self.damage = 5

    def update(self, system):
        self.pos[0] += self.vel[0] * math.cos(self.angle)
        self.pos[1] += self.vel[1] * math.sin(self.angle)

        for planet in system.bodies:
            dx = self.pos[0] - planet.pos[0]
            dy = self.pos[1] - planet.pos[1]
            dist = math.hypot(dx, dy)
            if dist <= planet.size + self.radius:
                system.reflectBullet(self, planet)

            for player in system.players.values():
                if player.distance(self) < self.radius + player.size:
                    if self in system.bullets:
                        system.bullets.remove(self)
                        player.damage(self.damage)


        if self.pos[0] < 0 or self.pos[0] > 1000 or self.pos[1] < 0 or self.pos[1] > 1000:
            system.bullets.remove(self)

class SolarSystem:
    def __init__(self):
        self.players = {}
        self.bullets = []
        self.alivePlayers = []
        self.bodies = []
        self.initialPlayerCount = 0

    def addBody(self, body):
        self.bodies.append(body)

    def addPlayer(self, player):
        self.players[player.id] = player
        self.initialPlayerCount += 1

    def removeBody(self, body):
        self.bodies.remove(body)

    def draw(self, screen):
        for body in self.bodies:
            body.draw(screen)
        for player in self.players.values():
            player.draw(screen)
        for bullet in self.bullets:
            pygame.draw.circle(screen, (0, 150, 150), bullet.pos, bullet.radius)

    def update(self, inputs, p):
        if p in self.players:
            if not self.players[p].alive:
                if p in self.alivePlayers:
                    self.alivePlayers.remove(p)
                if not inputs["isHost"]:
                    del self.players[p]
                    return False
                else:
                    del self.players[p]
                    return True
        else:
            return

        self.players[p].update(inputs, self)
        if len(self.alivePlayers) > (0 if self.initialPlayerCount == 1 else 1):
            if inputs["isHost"] or p == self.alivePlayers[0]:
                for bullet in self.bullets:
                    bullet.update(self)
                self.applyGravity()

    def getStrongestPlanet(self, player):
        strongest = None
        maxForce = 0
        for planet in self.bodies:
            direction = planet.pos - player.pos
            distance = direction.length()
            if distance < 1:
                continue
            force = planet.gravity / (distance ** 2)
            if force > maxForce:
                maxForce = force
                strongest = planet
        return strongest

    def applyGravity(self):
        for player in self.players.values():
            strongestGrav = Vector2(0, 0)
            maxStrength = 0
            closestPlanet = None

            for planet in self.bodies:
                grav = planet.computeGravity(player)
                if grav.length() > maxStrength:
                    strongestGrav = grav
                    maxStrength = grav.length()
                    closestPlanet = planet

            if player.vel.dot(strongestGrav) > 0:
                multiplier = 3.5
            else:
                multiplier = 1.5

            player.vel += strongestGrav * multiplier
            player.currentPlanet = closestPlanet

            player.onPlanet = False

            for planet in self.bodies:
                if self.colliding(planet, player) and planet == player.currentPlanet:
                    player.onPlanet = True
                    player.canJump = True
                    player.currentPlanet = planet
                    player.fixCollision()
                    player.alignToPlanet()
                    player.vel *= 0.99
                    break

    def colliding(self, first, second):
        if first.distance(second) < first.size + second.size:
            return True

    def reflectBullet(self, bullet, planet):
        dx = bullet.pos[0] - planet.pos[0]
        dy = bullet.pos[1] - planet.pos[1]
        normal = Vector2(dx, dy).normalize()

        incoming = Vector2(math.cos(bullet.angle), math.sin(bullet.angle))
        reflected = incoming.reflect(normal)
        bullet.angle = math.atan2(reflected.y, reflected.x)

        bullet.pos = list(planet.pos + normal * (planet.size + bullet.radius))
        if bullet.damage > 1:
            bullet.damage -= 1
        elif bullet in self.bullets:
            self.bullets.remove(bullet)

class Game:
    def __init__(self):
        self.system = SolarSystem()
        self.generatePlanets()

    def update(self, inputs, p):
         self.system.update(inputs, p)

    def addPlayer(self, p):
        self.system.players[p] = (Player(Vector2(550, 550), self.system, p, colour=(random.randint(0,255), random.randint(0,255), random.randint(0,255))))

    def draw(self, screen):
        self.system.draw(screen)

    def generatePlanets(self):
        self.system.bodies = []
        while len(self.system.bodies) < 8:
            Planet(Vector2(random.randint(100, 900), random.randint(100, 900)), self.system, 400, size=random.randint(40, 50))

            delList = []
            for planet1 in self.system.bodies:
                suitable = False
                for planet2 in self.system.bodies:
                    if planet1.distance(planet2) < planet1.size + planet2.size + 100 and planet1 != planet2:
                        if planet1 not in delList and planet2 not in delList:
                            delList.append(planet1)
                    if planet1.distance(planet2) < 400 and planet1 != planet2:
                        suitable = True
                if not suitable and planet1 not in delList:
                    delList.append(planet1)
            if len(self.system.bodies) - len(delList) > 0:
                for body in delList:
                    self.system.bodies.remove(body)
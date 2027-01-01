"""Hardware-independent rules for the badge's short demonstration games."""

DIFFICULTIES = ("Easy", "Medium", "Hard")
REACTION_WINDOWS = (2.0, 1.5, 1.0)
DODGE_SPEEDS = (60, 90, 130)
DODGE_INTERVALS = (1.3, 1.0, 0.7)
DODGE_DURATION = 30.0
PLAYER_SIZE = 48
PLAYER_Y = 157
OBSTACLE_SIZE = 16
FIELD_BOTTOM = PLAYER_Y + PLAYER_SIZE
MAX_OBSTACLES = 6


class ReactionGame:
    def __init__(self, difficulty, random_value):
        self.window = REACTION_WINDOWS[difficulty]
        self.random_value = random_value
        self.state = "release"
        self.attempts = 0
        self.best = None
        self.message = ""
        self.last_time = None

    def update(self, now, pressed):
        if self.state == "release" and not pressed:
            self.signal_at = now + 1.0 + 2.0 * self.random_value()
            self.state = "wait"
        elif self.state == "wait" and now >= self.signal_at:
            self.go_at = now
            self.state = "go"
        elif self.state == "go" and now - self.go_at >= self.window:
            self.finish_attempt("TIMEOUT", now)
        elif self.state == "feedback" and now >= self.feedback_until:
            self.state = "result" if self.attempts == 3 else "release"

    def press(self, now):
        if self.state == "wait":
            self.finish_attempt("FALSE START", now)
        elif self.state == "go":
            elapsed = now - self.go_at
            if elapsed >= self.window:
                self.finish_attempt("TIMEOUT", now)
            else:
                self.last_time = elapsed
                if self.best is None or elapsed < self.best:
                    self.best = elapsed
                self.finish_attempt("GOOD", now)

    def finish_attempt(self, message, now):
        self.attempts += 1
        self.message = message
        self.feedback_until = now + 0.9
        self.state = "feedback"


class DodgeGame:
    def __init__(self, difficulty, random_value):
        self.speed = DODGE_SPEEDS[difficulty]
        self.interval = DODGE_INTERVALS[difficulty]
        self.random_value = random_value
        self.state = "release"
        self.player_x = (320 - PLAYER_SIZE) / 2
        self.obstacles = [None] * MAX_OBSTACLES
        self.score = 0
        self.lives = 3
        self.remaining = DODGE_DURATION
        self.hit_until = 0

    def update(self, now, left, right):
        if self.state == "release":
            if not left and not right:
                self.state = "play"
                self.started_at = now
                self.last_at = now
                self.next_spawn = now + 0.4
            return
        if self.state != "play":
            return

        self.remaining = max(0, DODGE_DURATION - (now - self.started_at))
        if self.remaining == 0:
            self.state = "result"
            return

        elapsed = min(0.1, max(0, now - self.last_at))
        self.last_at = now
        self.player_x = max(0, min(320 - PLAYER_SIZE,
                                  self.player_x + (int(right) - int(left)) * 150 * elapsed))
        if now >= self.next_spawn:
            for index in range(MAX_OBSTACLES):
                if self.obstacles[index] is None:
                    self.obstacles[index] = [
                        int(self.random_value() * (320 - OBSTACLE_SIZE + 1)), 32.0
                    ]
                    break
            self.next_spawn = now + self.interval

        for index, obstacle in enumerate(self.obstacles):
            if obstacle is None:
                continue
            obstacle[1] += self.speed * elapsed
            x, y = obstacle
            hit = (x < self.player_x + PLAYER_SIZE and x + OBSTACLE_SIZE > self.player_x
                   and y < PLAYER_Y + PLAYER_SIZE and y + OBSTACLE_SIZE > PLAYER_Y)
            if hit:
                self.obstacles[index] = None
                self.lives -= 1
                self.hit_until = now + 0.4
                if self.lives == 0:
                    self.state = "result"
                    break
            elif y >= FIELD_BOTTOM:
                self.obstacles[index] = None
                self.score += 1

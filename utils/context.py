class SimpleContext:
    def __init__(self):
        self.history = []

    def add_user_input(self, user_input):
        self.history.append({"role": "user", "content": user_input})

    def add_agent_output(self, output):
        self.history.append({"role": "assistant", "content": output})

    def get_history(self):
        return self.history
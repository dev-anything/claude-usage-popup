import subprocess

class Agy():
    def __init__(self, name):
        self.__agent_name = name
    
    
    def get_usage(self):
        prompt_list = subprocess.run(f"{self.__agent_name} usage", shell=False, capture_output=True, text=True).stdout.split()
        
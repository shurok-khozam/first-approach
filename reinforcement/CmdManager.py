import time
import os
import signal
import subprocess

class CmdManager:
    def __init__(self, config):
        print("(Reinforcement) CmdManager.__init__()")
        self.config = config
        self.network_subprocess = None
        self.tshark_sniffing_subprocess = None

    def start_network_in_background(self, servers, attackers):
        cmd = self.config.network_command
        cmd = cmd.replace('[SERVERS]', f'{servers}').replace('[ATTACKERS]', f'{attackers}')
        self.network_subprocess = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE)
        time.sleep(15)
        print("(Reinforcement) --> Network started")

    def stop_network(self):
        self.network_subprocess.communicate(input="exit\n".encode('ascii'), timeout=4)
        time.sleep(4)
        print("(Reinforcement) <-- Network stopped")

    def get_tshark_interfaces(self):
        return subprocess.Popen(self.config.tshark_interfaces_command, shell=True, stdout=subprocess.PIPE).stdout.read().decode("ascii").split('\n')

    def start_tshark_sniffing(self, interfaces_ids):
        try:
            os.remove(self.config.tshark_pcap_file_path)
        except FileNotFoundError:
            pass
        cmd = self.config.tshark_sniffing_command.replace('[INTERFACES]', interfaces_ids)
        self.tshark_sniffing_subprocess = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, preexec_fn=os.setsid)
        time.sleep(2)
        print("(Reinforcement) --> TShark sniffing started")
    def stop_tshark_sniffing(self):
        os.killpg(os.getpgid(self.tshark_sniffing_subprocess.pid), signal.SIGTERM)
        time.sleep(2)
        print("(Reinforcement) <-- TShark sniffing stopped")

    def run_cic(self):
        print('(Reinforcement) --> Running CIC started')
        try:
            os.remove(self.config.cic_output_file_path)
        except FileNotFoundError:
            pass
        subprocess.Popen(self.config.cic_command, shell=True, stdin=subprocess.PIPE).communicate()
        print('(Reinforcement) <-- Running CIC finished')

    def read_ditg_logs(self):
        print('(Reinforcement) --> Running DITG ITGDec started')
        subprocess.Popen(self.config.ditg_logs_command, shell=True, stdin=subprocess.PIPE).communicate()
        print('(Reinforcement) <-- Running DITG ITGDec started')



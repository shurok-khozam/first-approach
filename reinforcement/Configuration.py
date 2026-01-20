from datetime import datetime
import os

class Configuration():

    def __init__(self):
        print("(Reinforcement) Configuration.__init__()")
        # API
        self.api_link = "http://localhost:5000"

        # Network
        self.network_dir = os.getcwd() + "/../network"
        self.network_entrypoint = f'{self.network_dir}/EntryPoint.py'
        self.network_command = f'python3 {self.network_entrypoint} --servers [SERVERS] --attackers [ATTACKERS] --manuel-receivers --testing-host'

        # Temp directory
        self.tmp_dir = os.getcwd() + "/tmp"

        # TShark Config
        self.tshark_interfaces_command = 'tshark -D'
        self.tshark_pcap_file_name = 'tshark_out.pcap'
        self.tshark_pcap_file_path = f'{self.tmp_dir}/{self.tshark_pcap_file_name}'
        self.tshark_sniffing_command = f'tshark [INTERFACES] -w {self.tshark_pcap_file_path}'  # INTERFACES to be replaced e.g: -i 1 -i 2

        # CIC Flow Meter Configuration
        self.cic_output_dir = f'{self.tmp_dir}/cic_out'
        self.cic_dir = "/home/mininet-user/CIC/CICFlowMeter"
        self.cic_command = f'gradle --settings-file {self.cic_dir}/settings.gradle exeCMD -Psource="{self.tshark_pcap_file_path}" -Pdestination="{self.cic_output_dir}"'
        self.cic_output_file_path = f'{self.cic_output_dir}/{self.tshark_pcap_file_name}_Flow.csv'

        # DITG logs
        self.ditg_directory = '/home/mininet-user/D-ITG-2.8.1-r1023-src/D-ITG-2.8.1-r1023/bin'
        self.ditg_logs_file_path = f'{self.tmp_dir}/ITGRecv.log'
        self.ditg_logs_command = f'{self.ditg_directory}/ITGDec {self.ditg_logs_file_path}'

        # Results folder
        self.results_folder = os.getcwd() + "/results"
        if not os.path.exists(self.results_folder):
            os.makedirs(self.results_folder)
        self.running_time = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        self.current_train_folder = f"{self.results_folder}/train_{self.running_time}"
        if not os.path.exists(self.current_train_folder):
            os.makedirs(self.current_train_folder)
        # Figures
        self.figures_folder = self.current_train_folder + "/figs"
        if not os.path.exists(self.figures_folder):
            os.makedirs(self.figures_folder)
        print(f"(Reinforcement) ==> All figures will be saved in {self.figures_folder}")

        # information about attacker, server, normal hosts
        self.data_folder = self.current_train_folder + "/data"
        if not os.path.exists(self.data_folder):
            os.makedirs(self.data_folder)
        print(f"(Reinforcement) ==> All data will be saved in {self.data_folder}")

        # CIC results
        self.cic_folder = self.current_train_folder + "/cic"
        if not os.path.exists(self.cic_folder):
            os.makedirs(self.cic_folder)
        print(f"(Reinforcement) ==> All CIC results will be saved in {self.cic_folder}")


        # RL Models
        self.rl_models_folder = self.current_train_folder + "/models"
        if not os.path.exists(self.rl_models_folder):
            os.makedirs(self.rl_models_folder)
        print(f"(Reinforcement) ==> All RL Models will be saved in {self.rl_models_folder}")

        # Rewards
        self.rl_stats_folder = self.current_train_folder + "/rl_stats"
        if not os.path.exists(self.rl_stats_folder):
            os.makedirs(self.rl_stats_folder)
        print(f"(Reinforcement) ==> All RL Stats (rewards, etc...) will be saved in {self.rl_stats_folder}")

        # Configs
        self.configs_folder = self.current_train_folder + "/configs"
        if not os.path.exists(self.configs_folder):
            os.makedirs(self.configs_folder)
        print(f"(Reinforcement) ==> All Configs will be saved in {self.configs_folder}")
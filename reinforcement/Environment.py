import random
import csv
import time
import numpy as np

from Configuration import Configuration
from HttpClient import HttpClient
from CmdManager import CmdManager
from decimal import Decimal

import tensorflow as tf

class Environment():

    def __init__(self):
        print("(Reinforcement) Environment.__init__()")
        self.episodes = 25 # 25
        self.steps = 40 # 40
        self.step_duration = 55 # seconds
        self.attack_duration = 20 # seconds
        self.tshark_processing_duration = 15 # seconds
        self.transmission_time = self.step_duration - self.tshark_processing_duration # seconds
        self.after_attack_duration = (self.step_duration - self.attack_duration) - self.tshark_processing_duration # seconds
        self.nbr_hosts = 4
        self.hosts = []
        self.hosts_ordered = []
        self.interfaces = []
        self.nbr_of_servers = 1
        self.servers = []
        self.normal_hosts = []
        self.attacker_hosts = []
        self.victim_servers = []
        self.nbr_of_attackers = 1
        self.nbr_normal_hosts = self.nbr_hosts - (self.nbr_of_attackers + self.nbr_of_servers)

        # RL ENV
        #   # State
        self.NBR_STATE_METRICS = 13
        self.INPUT_SHAPE = (self.nbr_hosts, self.NBR_STATE_METRICS)

        #   # Actions
        self.NBR_POSSIBLE_HOST_ACTIONS = 2
        self.DECREASE_BW = 0
        self.INCREASE_BW = 1
        self.OUTPUT_SHAPE = (self.nbr_hosts - self.nbr_of_servers) * self.NBR_POSSIBLE_HOST_ACTIONS + 1 # the additional 1 action for Do-Nothing
        self.ACTIONS = []
        self.MAX_DO_NOTHING_ACTION_BEFORE_PENALTY = 5
        self.DO_NOTHING_ACTION_SUCCESSIVE_COUNTER = 0

        # Bandwidth
        self.MIN_BW = 0.01
        self.MAX_BW = 3.1
        self.DECREASING_FACTOR = 0.3
        self.INCREASING_FACTOR = 0.3

        # Reward related factors
        self.alpha_packet_loss = 0 # nullifying alpha 0.05
        self.beta_delay = 1 # concentrating on delay 0.45
        self.tolerable_PKT_loss_percentage = 0.01
        self.tolerable_delay_ms = 6.5  #
        self.max_PKT_loss_percentage = 0.8
        self.max_delay_ms = 600 # originally 400

        # Episode scope variables
        self.last_recorded_delay = 0.0
        self.before_last_recorded_delay = 0.0

        # TODO: Future improvement (composite action)
        # self.DECREASE_BW = 0
        # self.STAY_BW = 1
        # self.INCREASE_BW = 2

    def update_hosts(self):
        self.hosts = []
        for i in range(1, self.nbr_hosts + 1):
            self.hosts.append(f'h{i}')
        print(f"(Reinforcement) ==> environment.hosts = {self.hosts}")

    def update_interfaces(self, interfaces):
        self.interfaces = interfaces
        print(f"(Reinforcement) ==> environment.interfaces = {self.interfaces}")

    def perform_setup(self):
        self.servers = []
        self.normal_hosts = []
        self.attacker_hosts = []
        self.victim_servers = []

        self.server_election()
        self.attacker_election()

        self.hosts_ordered = []
        self.ACTIONS = []
        for server in self.servers:
            self.hosts_ordered.append(server)
            # TODO: uncomment action if need to change server's BW
            # for j in range(self.NBR_POSSIBLE_HOST_ACTIONS):
            #     self.ACTIONS.append(f'{server}:{j}')
        for attacker in self.attacker_hosts:
            self.hosts_ordered.append(attacker)
            for j in range(self.NBR_POSSIBLE_HOST_ACTIONS):
                self.ACTIONS.append(f'{attacker}:{j}')
        for host in self.normal_hosts:
            self.hosts_ordered.append(host)
            for j in range(self.NBR_POSSIBLE_HOST_ACTIONS):
                self.ACTIONS.append(f'{host}:{j}')

        self.ACTIONS.append('NOTHING')

        print(self.hosts_ordered)
        print(self.ACTIONS)

        self.DO_NOTHING_ACTION_SUCCESSIVE_COUNTER = 0
        self.last_recorded_delay = 0.0
        self.before_last_recorded_delay = 0.0

    def server_election(self):
        found_servers = 0
        while found_servers < self.nbr_of_servers:
            server_index = random.randint(0, len(self.hosts) - 1)
            server = self.hosts[server_index]
            # server = 'h1' # TODO: remove (to be used to fix server)
            if server not in self.servers:
                self.servers.append(server)
                found_servers = found_servers + 1
                print(f'(Reinforcement) ==> electing server {server}')
        for host in self.hosts:
            if host not in self.servers:
                self.normal_hosts.append(host)

    def attacker_election(self):
        found_attackers = 0
        while found_attackers < self.nbr_of_attackers:

            attacker_index = random.randint(0, len(self.normal_hosts)-1)
            attacker = self.normal_hosts[attacker_index]
            # attacker = 'h4' # TODO: remove (to be used to fix attacker)

            if attacker not in self.attacker_hosts:
                self.attacker_hosts.append(attacker)
                self.normal_hosts.remove(attacker)
                found_attackers = found_attackers + 1

                victim_server_index = random.randint(0, len(self.servers) - 1)
                victim_server = self.servers[victim_server_index]

                if victim_server not in self.victim_servers:
                    self.victim_servers.append(victim_server)

                print(f'(Reinforcement) ==> electing attacker {attacker}')

    def get_tshark_interfaces_ids(self, cmd):
        tshark_interfaces = cmd.get_tshark_interfaces()
        tshark_interfaces_ids = ''
        for i in range(len(tshark_interfaces)):
            tshark_interface_components = tshark_interfaces[i].split('.')
            if len(tshark_interface_components) == 2:
                for j in range(len(self.interfaces)):
                    if self.interfaces[j] == tshark_interface_components[1].strip():
                        print(
                            f'(Reinforcement) ==> interface {self.interfaces[j]} has id {tshark_interface_components[0]}')
                        tshark_interfaces_ids = f'{tshark_interfaces_ids} -i {tshark_interface_components[0]}'
        return tshark_interfaces_ids

    def read_cic_flow_file(self, config):
        print(f'(Reinforcement) ==> Started reading PCAP file {config.cic_output_file_path}')
        data = []
        with open(config.cic_output_file_path, 'r', newline='') as csvfile:
            csv_reader = csv.DictReader(csvfile, delimiter=',')
            for row in csv_reader:
                data.append(row)
        print(f'(Reinforcement) <== Ended reading PCAP file')
        return data
    def get_state(self, config, cmd, http_client, tshark_interfaces_ids, sender_receiver_relation,
                  attacker_victim_relation, attack_types):
        http_client.reset_ditg_receivers()

        cmd.start_tshark_sniffing(tshark_interfaces_ids)

        # Start DITG sending
        for host in sender_receiver_relation:
            server = sender_receiver_relation[host]
            print(f'(Reinforcement) ==> Host {host} sending to server {server}')
            http_client.start_ditg_flow(host, server, self.step_duration * 1000)

        # Start attacks
        for attacker in attacker_victim_relation:
            victim_server = attacker_victim_relation[attacker]
            attack_type = attack_types[attacker]
            print(
                f'(Reinforcement) ==> attacker {attacker} is attacking victim {victim_server} with {attack_type} attack')
            # http_client.start_ddos_flooding_attack(attacker, victim_server, attack_type) # TODO: Uncomment when using Scapy-Flooding
            http_client.start_mhddos_attack(attacker, victim_server, attack_type)

        time.sleep(self.attack_duration)

        # End attacks
        for attacker in attacker_victim_relation:
            # http_client.stop_ddos_flooding_attack(attacker, attacker_victim_relation[attacker]) # TODO: Uncomment when using Scapy-Flooding
            http_client.stop_mhddos_attack(attacker, attacker_victim_relation[attacker])

        time.sleep(self.after_attack_duration)

        http_client.stop_all_ditg_flows()

        # End DITG sending

        time.sleep(self.tshark_processing_duration)

        cmd.stop_tshark_sniffing()

        cmd.run_cic()

        cmd.read_ditg_logs()

        cic_data = self.read_cic_flow_file(config)

        data_per_host = {}

        for host in self.hosts:  # All hosts (normal hosts, attackers and servers)
            host_data = {'tx_bytes': 0, 'rx_bytes': 0, 'bandwidth': 0,
                         'tx_packets': 0, 'rx_packets': 0, 'tx_packets_len': 0, 'rx_packets_len': 0,
                         'ack_cnt': 0.0, 'loss_pct': 0.0, 'is_connected': 0,
                         'pkts_s': 0.0, 'bytes_s': 0.0, 'delivered_pkts': 0.0}
            host_data['is_connected'] = 1 if http_client.get_host_status_connected(host).text == "True" else 0
            switch_interface_statistics = http_client.get_host_interface_statistics(host).text.replace("{", "").replace(
                "}", "").split(",")

            host_data['bandwidth'] = Decimal(http_client.get_host_bw(host).json()['bw'])

            for stat in switch_interface_statistics:
                item = stat.strip().split('=')
                key = item[0]
                value = item[1]
                if key == 'rx_bytes':
                    host_data['tx_bytes'] = int(value)
                elif key == 'tx_bytes':
                    host_data['rx_bytes'] = int(value)
            host_ip = http_client.get_ip_by_host_name(host).text
            fwd_host_flow_count = 0  # Counter for flows sent (forwarder) from host/attacker
            pkts_s = 0
            bytes_s = 0
            for cic_line in cic_data:
                line_pkts_s = float(cic_line['Flow Pkts/s'])
                line_bytes_s = float(cic_line['Flow Byts/s'])
                if (cic_line['Dst Port'] in ['0', '80', '8999']) and line_pkts_s >= 0 and line_bytes_s >= 0:
                    if cic_line['Src IP'] == host_ip:
                        fwd_host_flow_count = fwd_host_flow_count + 1
                        host_data['tx_packets'] = host_data['tx_packets'] + int(float(cic_line['Tot Fwd Pkts']))
                        host_data['rx_packets'] = host_data['rx_packets'] + int(float(cic_line['Tot Bwd Pkts']))
                        host_data['tx_packets_len'] = host_data['tx_packets_len'] + int(
                            float(cic_line['TotLen Fwd Pkts']))
                        host_data['rx_packets_len'] = host_data['rx_packets_len'] + int(
                            float(cic_line['TotLen Bwd Pkts']))
                        # percentage of transmitted PKTS to total NBR PKTS
                        tx_packets_to_all = float(cic_line['Tot Fwd Pkts']) / (
                                    float(cic_line['Tot Fwd Pkts']) + float(cic_line['Tot Bwd Pkts']))
                        host_data['ack_cnt'] = host_data['ack_cnt'] + (
                                    float(cic_line['ACK Flag Cnt']) * tx_packets_to_all)
                        # Only for DITG senders And Attackers -->
                        pkts_s = pkts_s + line_pkts_s
                        bytes_s = bytes_s + line_bytes_s
                    elif cic_line['Dst IP'] == host_ip:
                        # When the host is the Destination, his fwd packets are flow's bwd packets
                        host_data['tx_packets'] = host_data['tx_packets'] + int(float(cic_line['Tot Bwd Pkts']))
                        host_data['rx_packets'] = host_data['rx_packets'] + int(float(cic_line['Tot Fwd Pkts']))
                        host_data['tx_packets_len'] = host_data['tx_packets_len'] + int(
                            float(cic_line['TotLen Bwd Pkts']))
                        host_data['rx_packets_len'] = host_data['rx_packets_len'] + int(
                            float(cic_line['TotLen Fwd Pkts']))
                        rx_packets_to_all = float(cic_line['Tot Bwd Pkts']) / (
                                    float(cic_line['Tot Fwd Pkts']) + float(cic_line['Tot Bwd Pkts']))
                        host_data['ack_cnt'] = host_data['ack_cnt'] + (
                                    float(cic_line['ACK Flag Cnt']) * rx_packets_to_all)
            if fwd_host_flow_count > 0:
                # Only if the current host is a sender (normal host/attacker)
                host_data['pkts_s'] = pkts_s / fwd_host_flow_count
                host_data['bytes_s'] = bytes_s / fwd_host_flow_count
                host_data['loss_pct'] = (host_data['tx_packets'] - host_data['ack_cnt']) / host_data['tx_packets']
                if host_data['loss_pct'] <= 0:
                    host_data['loss_pct'] = 0.001
                host_data['delivered_pkts'] = host_data['tx_packets'] - (
                            host_data['tx_packets'] * host_data['loss_pct'])

            data_per_host[host] = host_data

        for server in self.servers:
            data_per_host[server]['pkts_s'] = data_per_host[server]['rx_packets'] / (
                        self.attack_duration + self.after_attack_duration)
            data_per_host[server]['bytes_s'] = data_per_host[server]['rx_packets_len'] / (
                        self.attack_duration + self.after_attack_duration)
            data_per_host[server]['loss_pct'] = (data_per_host[server]['rx_packets'] - data_per_host[server][
                'ack_cnt']) / data_per_host[server]['rx_packets']
            if data_per_host[server]['loss_pct'] <= 0:
                data_per_host[server]['loss_pct'] = 0.001
            data_per_host[server]['delivered_pkts'] = data_per_host[server]['rx_packets'] - (
                        data_per_host[server]['rx_packets'] * data_per_host[server]['loss_pct'])

        return data_per_host

    def transform_state_dict_to_array(self, data_per_host):

        nn_input = np.zeros(self.INPUT_SHAPE)
        # current state is a dictionary of 14 value for 4 variables
        # DDQN Input:
        # nn_input: Array of 4 * 13

        #                       1                 2           3           4          5           6              7               8             9       10            11        12      13
        #                       tx_bytes        rx_bytes   bandwidth    tx_packets  rx_packets   tx_packets_len  rx_packets_len  ack_cnt  loss_pct  is_connected  pkts_s  bytes_s  delivered_pkts
        #                   --------------- -------------- -----------  --------   ---------   --------    --------------   -------------    -------   -------   ---------   -----    -------   -----------------------------------
        #    h1     |          |           |                |           |           |           |          |           |                   |           |           |           |               |           |
        #
        #    h2  I          --------------- -------------- -----------  --------   ---------   --------    --------------   -------------    -------   -------   ---------   -----    -------   ---------------------
        #                   - |           |                |           |           |           |          |           |                   |           |           |           |               |           |
        #    :              --------------- -------------- -----------  --------   ---------   --------    --------------   -------------    -------   -------   ---------   -----    -------   ---------------------
        #                    |           |                |           |           |           |          |           |                   |           |           |           |               |           |
        #    :              --------------- -------------- -----------  --------   ---------   --------    --------------   -------------    -------   -------   ---------   -----    -------   ---------------------
        #                    |           |                |           |           |           |          |           |                   |           |           |           |               |           |
        #    hn            --------------- -------------- -----------  --------   ---------   --------    --------------   -------------    -------   -------   ---------   -----    -------   ---------------------
        #
        host_index = 0
        for host in self.hosts_ordered:
            metric_index = 0
            for metric in data_per_host[host]:
                nn_input[host_index, metric_index] = data_per_host[host][metric]
                metric_index = metric_index + 1
            host_index = host_index + 1
        return nn_input.astype(np.float64)


    def fixed_normalization(self, features_transposed, current_range, normed_range):
        # Source https://stackoverflow.com/questions/50346017/how-to-normalize-input-data-for-models-in-tensorflow
        current_min, current_max = tf.expand_dims(current_range[:, 0], 1), tf.expand_dims(current_range[:, 1], 1)
        normed_min, normed_max = tf.expand_dims(normed_range[:, 0], 1), tf.expand_dims(normed_range[:, 1], 1)
        x_normed = (features_transposed - current_min) / (current_max - current_min)
        x_normed = x_normed * (normed_max - normed_min) + normed_min
        return x_normed

    def normalize_and_scale_state(self, data_per_host):
        features = tf.transpose(data_per_host)
        feature_ranges = np.array([[0.0, self.calculate_max_scale(400000000.0, 300000000.0, 300000000.0)], # tx_bytes
                          [0.0, self.calculate_max_scale(300000000.0,9000000.0 , 500000000.0)], # rx_bytes
                          [self.MIN_BW, self.MAX_BW], # bandwidth
                          [0.0, self.calculate_max_scale(400000.0, 20000.0, 300000.0)], # tx_packets
                          [0.0, self.calculate_max_scale(300000.0,20000.0,400000.0)], # rx_packets
                          [0.0, self.calculate_max_scale(30000000.0,20000000.0,50000.0 )], # tx_packets_len
                          [0.0, self.calculate_max_scale(50000.0, 0.0, 30000000.0)], # rx_packets_len
                          [0.0, self.calculate_max_scale(400000.0, 20000.0, 200000.0)], # ack_cnt
                          [0.0, 1.0], # loss_pct
                          [0.0, 1.0], # is_connected
                          [0.0, self.calculate_max_scale(20000.0, 3000.0, 20000.0)], # pkts_s
                          [0.0, self.calculate_max_scale(20000000.0, 600000.0, 800000.0)], # bytes_s
                          [0.0, self.calculate_max_scale(400000.0, 20000.0, 200000.0)] # delivered_pkts
                          ])
        features = self.fixed_normalization(features, feature_ranges, np.array([[0.0, 1.0]]))
        return tf.transpose(features)

    def calculate_max_scale(self, max_attackers, max_hosts, max_servers):
        return max(max_attackers, max_hosts, max_servers)

    def transform_state_dict_to_vector(self, data_per_host):
        data_array = self.transform_state_dict_to_array(data_per_host)
        return data_array.flatten()

    def transform_state_dict_to_normalized_vector(self, data_per_host):
        data_array = self.transform_state_dict_to_array(data_per_host)
        data_array = self.normalize_and_scale_state(data_array)
        return data_array.numpy().flatten()

    def apply_action(self, config: Configuration, cmd: CmdManager, http_client: HttpClient, tshark_interfaces_ids, sender_receiver_relation,
                  attacker_victim_relation, attack_types, action: int):
        print(f"(Reinforcement) ==> Applying action: {action}")
        action_can_be_taken = False
        if action != len(self.ACTIONS) - 1: # IF action is not NOTHING (last action)
            self.DO_NOTHING_ACTION_SUCCESSIVE_COUNTER = 0
            action_literal = self.ACTIONS[action]
            print(f"(Reinforcement) ==> Applying action: {action} ==> {action_literal}")
            host, host_action = action_literal.split(':')
            host_bw = Decimal(http_client.get_host_bw(host).json()['bw'])
            if int(host_action) == self.DECREASE_BW and host_bw - Decimal(self.DECREASING_FACTOR) >= Decimal(f'{self.MIN_BW}'):
                http_client.decrease_host_bw(host, self.DECREASING_FACTOR)
                action_can_be_taken = True
                print(f"(Reinforcement) ==> Applying action: {action} ==> {action_literal} ==> Applied")
            elif int(host_action) == self.INCREASE_BW and host_bw + Decimal(self.INCREASING_FACTOR) <= Decimal(f'{self.MAX_BW}'):
                http_client.increase_host_bw(host, self.INCREASING_FACTOR)
                action_can_be_taken = True
                print(f"(Reinforcement) ==> Applying action: {action} ==> {action_literal} ==> Applied")
        else:
            self.DO_NOTHING_ACTION_SUCCESSIVE_COUNTER = self.DO_NOTHING_ACTION_SUCCESSIVE_COUNTER + 1
            action_can_be_taken = True
            print(f"(Reinforcement) ==> Applying action: {action} ==> NOTHING ==> Applied")
        new_state = self.get_state(config, cmd, http_client, tshark_interfaces_ids, sender_receiver_relation,
                  attacker_victim_relation, attack_types)



        reward, done, avg_PKT_loss_percentage, avg_real_delay = self.calculate_reward(new_state, action_can_be_taken)
        return (new_state, reward, done, avg_PKT_loss_percentage, avg_real_delay)


    def calculate_delay(self, data_per_host):
        print("(Reinforcement) ==> Calculating delay")
        sum_real_delay = 0
        transmission_time_ms = (self.transmission_time * 1000)
        for host in self.normal_hosts:
            host_delay = 0
            if data_per_host[host]['delivered_pkts'] == 0:
                host_delay = transmission_time_ms
            else:
                host_delay = (transmission_time_ms / data_per_host[host]['delivered_pkts'])
            print(f'(Reinforcement) ====> Host {host} has real delay of {host_delay} ms')
            sum_real_delay = sum_real_delay + host_delay

        max_real_delay = self.max_delay_ms  # transmission_time_ms 30000 ms => 600 ms
        avg_real_delay = sum_real_delay / self.nbr_normal_hosts  # ms (for packet)
        print(f'(Reinforcement) ====> Calculated avg_real_delay = {avg_real_delay} ms')

        return avg_real_delay

    def calculate_reward(self, data_per_host, action_can_be_taken):
        print("(Reinforcement) ==> Calculating reward")

        total_loss_pct = 0
        for host in self.normal_hosts:
            total_loss_pct = total_loss_pct + data_per_host[host]['loss_pct']
        avg_PKT_loss_percentage = total_loss_pct / self.nbr_normal_hosts

        avg_real_delay = self.calculate_delay(data_per_host)

        if avg_real_delay >= self.max_delay_ms:
            reward = -3 # -2.5 (original value)
            done = True
        elif avg_real_delay <= self.tolerable_delay_ms:
            reward = 3 # +2.5 (original value)
            done = True
        elif self.DO_NOTHING_ACTION_SUCCESSIVE_COUNTER > self.MAX_DO_NOTHING_ACTION_BEFORE_PENALTY:
            reward = -0.5 # -0.5 (original value)
            done = False
        elif not action_can_be_taken:
            reward = -2
            done = False
        else:
            if avg_real_delay - 0.2 >= self.last_recorded_delay:
                reward = -1
            elif avg_real_delay + 0.2 <= self.last_recorded_delay:
                reward = 1
            else:
                reward = -0.1
            done = False
        self.last_recorded_delay = avg_real_delay

        print("<-----> result after calculating reward_delay: reward = " + str(reward))
        return reward, done, avg_PKT_loss_percentage, avg_real_delay

    def calculate_reward_old(self, data_per_host, action_can_be_taken):
        # Rewards
        print("(Reinforcement) ==> Calculating reward")
        # loss packets, delay fo normal hosts
        # tolerable packet loss (1 %), max delay (are fixed variables)
        total_loss_pct = 0
        for host in self.normal_hosts:
            total_loss_pct = total_loss_pct + data_per_host[host]['loss_pct']

        # start calculating reward_packet_loss
        avg_PKT_loss_percentage = total_loss_pct / self.nbr_normal_hosts


        reward_packet_loss = 0.2 - (avg_PKT_loss_percentage) # value in range [-0.8, +0.2]
        print(f'(Reinforcement) ====> result after calculating reward_packet_loss: reward_packet_loss = {reward_packet_loss} for avg_PKT_loss_percentage = {avg_PKT_loss_percentage}')

        # start calculating reward_delay
        sum_real_delay = 0
        transmission_time_ms = (self.transmission_time * 1000)
        for host in self.normal_hosts:
            host_delay = 0
            if data_per_host[host]['delivered_pkts'] == 0:
                host_delay = transmission_time_ms
            else:
                host_delay = (transmission_time_ms / data_per_host[host]['delivered_pkts'])
            print(f'(Reinforcement) ====> Host {host} has real delay of {host_delay} ms')
            sum_real_delay = sum_real_delay + host_delay

        max_real_delay = self.max_delay_ms # transmission_time_ms 30000 ms => 600 ms
        avg_real_delay = sum_real_delay/self.nbr_normal_hosts # ms (for packet)


        reward_delay = 10 * (0.2 - (avg_real_delay/max_real_delay)) # [-8, +2] (original value [-0.8, +0.2] without "10 *")
        reward_delay_modified = ((16 / 10) * (reward_delay +8) - 8) / 8

        print(f'(Reinforcement) ====> result after calculating reward_delay: reward_delay = {reward_delay} for avg_real_delay = {avg_real_delay} ms')

        # start calculating the weighted formula of the reward
        # 0.2 x reward + 0.3 x loss = [-0.4, 0.1]
        #reward = self.alpha_packet_loss * reward_packet_loss + self.beta_delay * reward_delay # [-8, +2] Old: [-0.4, 0.1]
        reward = self.alpha_packet_loss * reward_packet_loss + self.beta_delay * reward_delay_modified  # [-8, +8] Old: [-8, +2]
        #print(f'(Reinforcement) ====> reward = {self.alpha_packet_loss}*{reward_packet_loss} + {self.beta_delay}*{reward_delay} = {reward}')
        print(f'(Reinforcement) ====> reward = {self.alpha_packet_loss}*{reward_packet_loss} + {self.beta_delay}*{reward_delay_modified} = {reward}')

        if avg_PKT_loss_percentage >= self.max_PKT_loss_percentage or avg_real_delay >= self.max_delay_ms:
            reward = -3 # -2.5 (original value)
            done = True
        elif avg_PKT_loss_percentage <= self.tolerable_PKT_loss_percentage and avg_real_delay <= self.tolerable_delay_ms:
            reward = 3 # +2.5 (original value)
            done = True
        elif self.DO_NOTHING_ACTION_SUCCESSIVE_COUNTER > self.MAX_DO_NOTHING_ACTION_BEFORE_PENALTY:
            reward = -1 # -0.5 (original value)
            done = False
        elif not action_can_be_taken:
            reward = -1
            done = False
        else:
            done = False
        # done = False # TODO: testing purposes only, never have Done

        print("<-----> result after calculating reward_delay: reward = " + str(reward))
        return reward, done, avg_PKT_loss_percentage, avg_real_delay

    def reset(self):
        print("----> Environment reset")
        self.currentState = np.zeros(self.INPUT_SHAPE)
        return self.currentState

    def print_action(self, action):
        if action is not None:
            if action == self.DECREASE_BW :
                print("### Choosing Decrease")
            elif action == self.INCREASE_BW :
                print("### Choosing Increase")
            else:
                print("### Choosing Same")

    # TODO: Use the following function in future improvement when using composed actions (action with sub-actions)
    def _NOT_USED_define_action_FUTURE_IMPROVEMENT(self):

        #######################################
        # Actions #############################
        #######################################
        #   0      :   Decrease Bandwidth
        #   1      :  Stay Bandwidth the same
        #   2      :   Increase Bandwidth

        CHANGES = (self.DECREASE_BW, self.STAY_BW, self.INCREASE_BW)
        ACTIONS = np.zeros(self.OUTPUT_SHAPE)
        for i in range(self.OUTPUT_SHAPE):
            ACTIONS[i] = i

        MAPPING = {}
        i = 0
        for j in range(len(CHANGES)):
            for k in range(len(CHANGES)):
                for l in range(len(CHANGES)):
                    for m in range(len(CHANGES)):
                        MAPPING[ACTIONS[i]] = [CHANGES[j], CHANGES[k], CHANGES[l], CHANGES[m]]

                        i += 1
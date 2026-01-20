import random
import numpy as np
import csv
from decimal import Decimal
from Configuration import Configuration
from Environment import Environment
from HttpClient import HttpClient
from CmdManager import CmdManager
from DdqnAgent import DoubleDeepQNetwork
import matplotlib.pyplot as plt
import shutil

def copy_cic_step_file(config, new_file_name):
    new_file_full_path = f"{config.cic_folder}/{new_file_name}"
    original_file_full_path = f"{config.cic_output_file_path}"
    shutil.copyfile(original_file_full_path, new_file_full_path)


def get_available_attack_types():
    # available_attacks = ["ICMP", "NESTEA", "SYN"] # TODO: Uncomment when using Scapy-Flooding
    # available_attacks = ["ICMP", "TCP", "UDP", "SYN"]
    available_attacks = ["SYN"]
    return available_attacks

def get_attack_type():
    available_attacks = get_available_attack_types()
    attack_type_index = random.randint(0, len(available_attacks) - 1)
    return available_attacks[attack_type_index]

def get_headers():
    headers = ["tx_bytes",
               "rx_bytes",
               "bandwidth",
               "tx_packets",
               "rx_packets",
               "tx_packets_len",
               "rx_packets_len",
               "ack_cnt",
               "loss_pct",
               "is_connected",
               "pkts_s",
               "bytes_s",
               "delivered_pkts"]
    return headers

def save_file_with_headers(filepath, data, headers):
    with open(filepath, 'w') as result_file:
        wr = csv.writer(result_file)
        wr.writerow(headers)
        np.savetxt(result_file, data, delimiter=',')

def save_file_with_headers_with_format(filepath, data, headers, fmt='%.18e'):
    with open(filepath, 'w') as result_file:
        wr = csv.writer(result_file)
        wr.writerow(headers)
        np.savetxt(result_file, data, delimiter=',', fmt=fmt)

def convert_to_episode_date(size, data_list):
    np_array = np.zeros((size))
    for i in range(len(data_list)):
        np_array[i] = data_list[i]
    return np_array

def generate_warning_file_if_necessary(config, file_name, new_state):
    headers = get_headers()
    headers.remove("bandwidth") # Cuz bandwidth is "Dec" type
    warnings = ""
    for host in new_state.keys():
        for header in headers:
            if(np.isnan(new_state[host][header])):
                warnings = warnings + f"\nISNAN: new_state[{host}][{header}]={new_state[host][header]}"
            elif (np.isinf(new_state[host][header])):
                warnings = warnings + f"\nISINF: new_state[{host}][{header}]={new_state[host][header]}"
            elif (new_state[host][header] < 0):
                warnings = warnings + f"\nNEGATIVE: new_state[{host}][{header}]={new_state[host][header]}"
    if len(warnings) > 0:
        warning_file = f"{config.current_train_folder}/{file_name}"
        f = open(warning_file, 'w')
        f.write(warnings)
        f.close()

def global_build_config_file(config: Configuration, env: Environment, ddqn_agent: DoubleDeepQNetwork):
    data_dict = [
        {"label": "episodes", "fmt": "%i", "value": env.episodes},
        {"label": "steps", "fmt": "%i", "value": env.steps},
        {"label": "step_duration", "fmt": "%i", "value": env.step_duration},
        {"label": "transmission_time", "fmt": "%i", "value": env.transmission_time},
        {"label": "attack_types", "fmt": "%s", "value": ",".join(get_available_attack_types())},
        {"label": "gamma", "fmt": "%.18e", "value": ddqn_agent.gamma},
        {"label": "epsilon_decay", "fmt": "%.18e", "value": ddqn_agent.epsilon_decay},
        {"label": "learning_rate", "fmt": "%.18e", "value": ddqn_agent.learning_rate},
        {"label": "batch_size", "fmt": "%i", "value": ddqn_agent.batch_size},
        {"label": "memory_size", "fmt": "%i", "value": ddqn_agent.memory_size},
        {"label": "update_target_each", "fmt": "%i", "value": ddqn_agent.update_target_each}
        ]
    conf_data = np.empty((1, len(data_dict)), dtype=object)
    fmt = ""
    labels = []
    for i in range(len(data_dict)):
        conf_data[0, i] = data_dict[i]["value"]
        labels.append(data_dict[i]["label"])
        if not fmt == "":
            fmt += ","
        fmt +=  data_dict[i]["fmt"]
    save_file_with_headers_with_format(f"{config.configs_folder}/Global Config.csv", conf_data, labels, fmt)



if __name__ == '__main__':
    print('(Reinforcement) ================> Main Started')
    config = Configuration()
    env = Environment()
    cmd = CmdManager(config)
    http_client = HttpClient(config)
    tot_rewards = 0
    total_rewards_per_episode = []
    epsilons = []
    ddqn_agent = DoubleDeepQNetwork(env)

    global_vars_to_print = {
        "max_attacker": {
            "tx_bytes": 0,
            "rx_bytes": 0,
            "bandwidth": 0,
            "tx_packets": 0,
            "rx_packets": 0,
            "tx_packets_len": 0,
            "rx_packets_len": 0,
            "ack_cnt": 0,
            "loss_pct": 0,
            "is_connected": 0,
            "pkts_s": 0,
            "bytes_s": 0,
            "delivered_pkts": 0
        },
        "max_host": {
            "tx_bytes": 0,
            "rx_bytes": 0,
            "bandwidth": 0,
            "tx_packets": 0,
            "rx_packets": 0,
            "tx_packets_len": 0,
            "rx_packets_len": 0,
            "ack_cnt": 0,
            "loss_pct": 0,
            "is_connected": 0,
            "pkts_s": 0,
            "bytes_s": 0,
            "delivered_pkts": 0
        },
        "max_server": {
            "tx_bytes": 0,
            "rx_bytes": 0,
            "bandwidth": 0,
            "tx_packets": 0,
            "rx_packets": 0,
            "tx_packets_len": 0,
            "rx_packets_len": 0,
            "ack_cnt": 0,
            "loss_pct": 0,
            "is_connected": 0,
            "pkts_s": 0,
            "bytes_s": 0,
            "delivered_pkts": 0
        }
    }

    global_build_config_file(config, env, ddqn_agent)

    for episode in range(1, env.episodes + 1):
        tot_rewards = 0
        episode_index = episode - 1
        current_state = env.reset()

        episode_rewards = []
        ddqn_agent.episode_loss = []
        episode_avg_packet_loss = []
        episode_avg_real_delays = []

        print(f'(Reinforcement) ==================> Episode {episode} Started')
        env.update_hosts()

        env.perform_setup()

        cmd.start_network_in_background(env.servers, env.attacker_hosts)

        env.update_interfaces(http_client.get_switches_interfaces())

        tshark_interfaces_ids = env.get_tshark_interfaces_ids(cmd)

        sender_receiver_relation = {}
        for host in env.normal_hosts:
            server_index = random.randint(0, len(env.servers) - 1)
            server = env.servers[server_index]
            sender_receiver_relation[host] = server

        attacker_victim_relation = {}
        attack_types = {}
        for attacker in env.attacker_hosts:
            victim_server_index = random.randint(0, len(env.victim_servers) - 1)
            victim_server = env.victim_servers[victim_server_index]
            attacker_victim_relation[attacker] = victim_server
            attack_types[attacker] = get_attack_type()
            # attack_types[attacker] = 'ICMP' # TODO: remove (to be used to fix attack type)

        # sender_receiver_relation = {} # TODO: remove (to be used to deactivate all attacks)

        # variables for each host

        attacker_state_variables = {}
        for attacker in env.attacker_hosts:
            attacker_state_variables[attacker] = {
                'filename': f'attacker_{attacker}_attackType_{attack_types[attacker]}.csv',
                'data': np.zeros((env.steps, env.NBR_STATE_METRICS))
            }
        server_state_variables = {}
        for server in env.servers:
            attacker_suffix = ""
            for attacker in env.attacker_hosts:
                if attacker_victim_relation[attacker] == server:
                    attacker_suffix = f"{attacker_suffix}_attacker_{attacker}_type_{attack_types[attacker]}"
            server_state_variables[server] = {
                'filename': f'server_{server}{attacker_suffix}.csv',
                'data': np.zeros((env.steps, env.NBR_STATE_METRICS))
            }
        normal_host_state_variables = {}
        for host in env.normal_hosts:
            normal_host_state_variables[host] = {
                'filename': f'host_{host}.csv',
                'data': np.zeros((env.steps, env.NBR_STATE_METRICS))
            }

        episode_hosts_bw = {}
        for host in env.hosts:
            episode_hosts_bw[host] = {'data': []}

        print(f'(Reinforcement) ====================> Init Step Started')

        new_state = env.get_state(config, cmd, http_client, tshark_interfaces_ids, sender_receiver_relation,
                                  attacker_victim_relation, attack_types)
        current_state = new_state
        env.last_recorded_delay = env.calculate_delay(current_state)
        env.before_last_recorded_delay = env.last_recorded_delay

        for i in range(1, 1):
            print(f'(Reinforcement) ====================> Init Step Started - Additional {i}')
            new_state = env.get_state(config, cmd, http_client, tshark_interfaces_ids, sender_receiver_relation,
                                      attacker_victim_relation, attack_types)
            current_state = new_state
            print(f'(Reinforcement) <==================== Init Step Ended - Additional {i}')
        print(current_state)

        print(f'(Reinforcement) <==================== Init Step Ended')

        for step in range(1, env.steps + 1):

            print(f'(Reinforcement) ====================> Step {step} (of episode {episode}) Started')

            action = ddqn_agent.action(env.transform_state_dict_to_normalized_vector(current_state))

            new_state, reward, done, avg_packet_loss, avg_real_delays= env.apply_action(config, cmd, http_client, tshark_interfaces_ids, sender_receiver_relation,
                                                                                        attacker_victim_relation, attack_types, action)

            episode_avg_packet_loss.append(avg_packet_loss)
            episode_avg_real_delays.append(avg_real_delays)
            print(new_state)

            generate_warning_file_if_necessary(config, f"Episode {episode} - Step {step} - Warning.txt", new_state)

            tot_rewards += reward
            episode_rewards.append(reward)

            ddqn_agent.store(env.transform_state_dict_to_normalized_vector(current_state), action,
                             reward, env.transform_state_dict_to_normalized_vector(new_state), done)

            current_state = new_state

            # Experience Replay
            if len(ddqn_agent.memory) > ddqn_agent.batch_size:
                ddqn_agent.experience_replay(ddqn_agent.batch_size)
            else:
                ddqn_agent.episode_loss.append(1)

            if done or (step % ddqn_agent.update_target_each == 0):
                ddqn_agent.update_target_from_model()

            do_break = False
            if done or step == env.steps:
                total_rewards_per_episode.append(tot_rewards)
                epsilons.append(ddqn_agent.epsilon)
                do_break = True

            step_index = step - 1
            # filling state information of each host in each step in order to be saved in a csv file after each episode
            for attacker in env.attacker_hosts:
                attacker_state_variables[attacker]['data'][step_index,:] = np.array([
                    new_state[attacker]['tx_bytes'],
                    new_state[attacker]['rx_bytes'],
                    new_state[attacker]['bandwidth'],
                    new_state[attacker]['tx_packets'],
                    new_state[attacker]['rx_packets'],
                    new_state[attacker]['tx_packets_len'],
                    new_state[attacker]['rx_packets_len'],
                    new_state[attacker]['ack_cnt'],
                    new_state[attacker]['loss_pct'],
                    new_state[attacker]['is_connected'],
                    new_state[attacker]['pkts_s'],
                    new_state[attacker]['bytes_s'],
                    new_state[attacker]['delivered_pkts']
                ])
                global_vars_to_print['max_attacker']['tx_bytes'] = max(global_vars_to_print['max_attacker']['tx_bytes'], new_state[attacker]['tx_bytes'])
                global_vars_to_print['max_attacker']['rx_bytes'] = max(global_vars_to_print['max_attacker']['rx_bytes'], new_state[attacker]['rx_bytes'])
                global_vars_to_print['max_attacker']['bandwidth'] = max(global_vars_to_print['max_attacker']['bandwidth'], new_state[attacker]['bandwidth'])
                global_vars_to_print['max_attacker']['tx_packets'] = max(global_vars_to_print['max_attacker']['tx_packets'], new_state[attacker]['tx_packets'])
                global_vars_to_print['max_attacker']['rx_packets'] = max(global_vars_to_print['max_attacker']['rx_packets'], new_state[attacker]['rx_packets'])
                global_vars_to_print['max_attacker']['tx_packets_len'] = max(global_vars_to_print['max_attacker']['tx_packets_len'], new_state[attacker]['tx_packets_len'])
                global_vars_to_print['max_attacker']['rx_packets_len'] = max(global_vars_to_print['max_attacker']['rx_packets_len'], new_state[attacker]['rx_packets_len'])
                global_vars_to_print['max_attacker']['ack_cnt'] = max(global_vars_to_print['max_attacker']['ack_cnt'], new_state[attacker]['ack_cnt'])
                global_vars_to_print['max_attacker']['loss_pct'] = max(global_vars_to_print['max_attacker']['loss_pct'], new_state[attacker]['loss_pct'])
                global_vars_to_print['max_attacker']['is_connected'] = max(global_vars_to_print['max_attacker']['is_connected'], new_state[attacker]['is_connected'])
                global_vars_to_print['max_attacker']['pkts_s'] = max(global_vars_to_print['max_attacker']['pkts_s'], new_state[attacker]['pkts_s'])
                global_vars_to_print['max_attacker']['bytes_s'] = max(global_vars_to_print['max_attacker']['bytes_s'], new_state[attacker]['bytes_s'])
                global_vars_to_print['max_attacker']['delivered_pkts'] = max(global_vars_to_print['max_attacker']['delivered_pkts'], new_state[attacker]['delivered_pkts'])

            for server in env.servers:
                server_state_variables[server]['data'][step_index,:] = np.array([
                    new_state[server]['tx_bytes'],
                    new_state[server]['rx_bytes'],
                    new_state[server]['bandwidth'],
                    new_state[server]['tx_packets'],
                    new_state[server]['rx_packets'],
                    new_state[server]['tx_packets_len'],
                    new_state[server]['rx_packets_len'],
                    new_state[server]['ack_cnt'],
                    new_state[server]['loss_pct'],
                    new_state[server]['is_connected'],
                    new_state[server]['pkts_s'],
                    new_state[server]['bytes_s'],
                    new_state[server]['delivered_pkts']
                ])
                global_vars_to_print['max_server']['tx_bytes'] = max(global_vars_to_print['max_server']['tx_bytes'], new_state[server]['tx_bytes'])
                global_vars_to_print['max_server']['rx_bytes'] = max(global_vars_to_print['max_server']['rx_bytes'], new_state[server]['rx_bytes'])
                global_vars_to_print['max_server']['bandwidth'] = max(global_vars_to_print['max_server']['bandwidth'], new_state[server]['bandwidth'])
                global_vars_to_print['max_server']['tx_packets'] = max(global_vars_to_print['max_server']['tx_packets'], new_state[server]['tx_packets'])
                global_vars_to_print['max_server']['rx_packets'] = max(global_vars_to_print['max_server']['rx_packets'], new_state[server]['rx_packets'])
                global_vars_to_print['max_server']['tx_packets_len'] = max(global_vars_to_print['max_server']['tx_packets_len'], new_state[server]['tx_packets_len'])
                global_vars_to_print['max_server']['rx_packets_len'] = max(global_vars_to_print['max_server']['rx_packets_len'], new_state[server]['rx_packets_len'])
                global_vars_to_print['max_server']['ack_cnt'] = max(global_vars_to_print['max_server']['ack_cnt'], new_state[server]['ack_cnt'])
                global_vars_to_print['max_server']['loss_pct'] = max(global_vars_to_print['max_server']['loss_pct'], new_state[server]['loss_pct'])
                global_vars_to_print['max_server']['is_connected'] = max(global_vars_to_print['max_server']['is_connected'], new_state[server]['is_connected'])
                global_vars_to_print['max_server']['pkts_s'] = max(global_vars_to_print['max_server']['pkts_s'], new_state[server]['pkts_s'])
                global_vars_to_print['max_server']['bytes_s'] = max(global_vars_to_print['max_server']['bytes_s'], new_state[server]['bytes_s'])
                global_vars_to_print['max_server']['delivered_pkts'] = max(global_vars_to_print['max_server']['delivered_pkts'], new_state[server]['delivered_pkts'])
            for normal_host in env.normal_hosts:
                normal_host_state_variables[normal_host]['data'][step_index,:] = np.array([
                    new_state[normal_host]['tx_bytes'],
                    new_state[normal_host]['rx_bytes'],
                    new_state[normal_host]['bandwidth'],
                    new_state[normal_host]['tx_packets'],
                    new_state[normal_host]['rx_packets'],
                    new_state[normal_host]['tx_packets_len'],
                    new_state[normal_host]['rx_packets_len'],
                    new_state[normal_host]['ack_cnt'],
                    new_state[normal_host]['loss_pct'],
                    new_state[normal_host]['is_connected'],
                    new_state[normal_host]['pkts_s'],
                    new_state[normal_host]['bytes_s'],
                    new_state[normal_host]['delivered_pkts']
                ])
                global_vars_to_print['max_host']['tx_bytes'] = max(global_vars_to_print['max_host']['tx_bytes'], new_state[normal_host]['tx_bytes'])
                global_vars_to_print['max_host']['rx_bytes'] = max(global_vars_to_print['max_host']['rx_bytes'], new_state[normal_host]['rx_bytes'])
                global_vars_to_print['max_host']['bandwidth'] = max(global_vars_to_print['max_host']['bandwidth'], new_state[normal_host]['bandwidth'])
                global_vars_to_print['max_host']['tx_packets'] = max(global_vars_to_print['max_host']['tx_packets'], new_state[normal_host]['tx_packets'])
                global_vars_to_print['max_host']['rx_packets'] = max(global_vars_to_print['max_host']['rx_packets'], new_state[normal_host]['rx_packets'])
                global_vars_to_print['max_host']['tx_packets_len'] = max(global_vars_to_print['max_host']['tx_packets_len'], new_state[normal_host]['tx_packets_len'])
                global_vars_to_print['max_host']['rx_packets_len'] = max(global_vars_to_print['max_host']['rx_packets_len'], new_state[normal_host]['rx_packets_len'])
                global_vars_to_print['max_host']['ack_cnt'] = max(global_vars_to_print['max_host']['ack_cnt'], new_state[normal_host]['ack_cnt'])
                global_vars_to_print['max_host']['loss_pct'] = max(global_vars_to_print['max_host']['loss_pct'], new_state[normal_host]['loss_pct'])
                global_vars_to_print['max_host']['is_connected'] = max(global_vars_to_print['max_host']['is_connected'], new_state[normal_host]['is_connected'])
                global_vars_to_print['max_host']['pkts_s'] = max(global_vars_to_print['max_host']['pkts_s'], new_state[normal_host]['pkts_s'])
                global_vars_to_print['max_host']['bytes_s'] = max(global_vars_to_print['max_host']['bytes_s'], new_state[normal_host]['bytes_s'])
                global_vars_to_print['max_host']['delivered_pkts'] = max(global_vars_to_print['max_host']['delivered_pkts'], new_state[normal_host]['delivered_pkts'])

            for host in env.hosts:
                episode_hosts_bw[host]['data'].append(Decimal(http_client.get_host_bw(host).json()['bw']))

            copy_cic_step_file(config, f"Episode {episode} - Step {step} - CIC results.csv")

            print(f'(Reinforcement) <==================== Step {step} (of episode {episode}) Ended')

            if do_break:
                break

        for normal_host in env.normal_hosts:
            save_file_with_headers(f"{config.data_folder}/Episode {episode} - {normal_host_state_variables[normal_host]['filename']}", normal_host_state_variables[normal_host]['data'], get_headers())
        for server in env.servers:
            save_file_with_headers(f"{config.data_folder}/Episode {episode} - {server_state_variables[server]['filename']}", server_state_variables[server]['data'], get_headers())
        for attacker in env.attacker_hosts:
            save_file_with_headers(f"{config.data_folder}/Episode {episode} - {attacker_state_variables[attacker]['filename']}", attacker_state_variables[attacker]['data'], get_headers())

        save_file_with_headers(f"{config.rl_stats_folder}/Episode {episode} - Rewards.csv", convert_to_episode_date(env.steps, episode_rewards), ["reward"])
        save_file_with_headers(f"{config.rl_stats_folder}/Episode {episode} - Loss Function.csv", convert_to_episode_date(env.steps, ddqn_agent.episode_loss), ["loss fn"])

        fig1 = plt.figure(f"Episode {episode} Reward")
        plt.plot(range(1, len(episode_rewards) + 1), episode_rewards, color='b', label='rewards')
        plt.legend()
        plt.xlim((1, env.steps))
        plt.xlabel("Steps")
        plt.ylabel("Reward")
        plt.title(f"Episode {episode} Reward")
        fig1.savefig(f"{config.figures_folder}/Episode {episode} - Reward.png")

        fig1 = plt.figure(f"Episode {episode} Loss Function")
        plt.plot(range(1, len(ddqn_agent.episode_loss) + 1), ddqn_agent.episode_loss, color='r', label='loss function')
        plt.legend()
        plt.xlim((1, env.steps))
        plt.xlabel("Steps")
        plt.ylabel("Loss function")
        plt.title(f"Episode {episode} Loss Function")
        fig1.savefig(f"{config.figures_folder}/Episode {episode} - Loss Function.png")

        fig3 = plt.figure(f"Episode {episode} PKT loss")
        plt.plot(range(1, len(episode_avg_packet_loss) + 1), [100 * x for x in episode_avg_packet_loss], color='b', label='pkt loss')
        plt.legend()
        plt.xlim((1, env.steps))
        plt.xlabel("Steps")
        plt.ylabel("PKT loss")
        plt.title(f"Episode {episode} PKT loss")
        fig3.savefig(f"{config.figures_folder}/Episode {episode} - PKT loss.png")

        fig4 = plt.figure(f"Episode {episode} AVG delay")
        plt.plot(range(1, len(episode_avg_real_delays) + 1), episode_avg_real_delays, color='r', label='avg delay')
        plt.legend()
        plt.xlim((1, env.steps))
        plt.xlabel("Steps")
        plt.ylabel("AVG delay")
        plt.title(f"Episode {episode} AVG delay")
        fig4.savefig(f"{config.figures_folder}/Episode {episode} - AVG delay.png")

        fig5 = plt.figure(f"Episode {episode} Hosts BW")
        for host in env.hosts:
            host_label = f'{host}'
            if host in env.servers:
                host_label = f'{host_label} (server)'
            elif host in env.attacker_hosts:
                host_label = f'{host_label} (attacker {attack_types[host]})'
            plt.plot(range(1, len(episode_hosts_bw[host]['data']) + 1), episode_hosts_bw[host]['data'], label=host_label)
        plt.legend()
        plt.xlim((1, env.steps))
        plt.xlabel("Steps")
        plt.ylabel("BW")
        plt.title(f"Episode {episode} Hosts BW")
        fig5.savefig(f"{config.figures_folder}/Episode {episode} - Hosts BW")

        print(f'(Reinforcement) <================== Episode {episode} Ended')

        cmd.stop_network()


    ddqn_agent.save_model(f"{config.rl_models_folder}/rl_model")

    fig = plt.figure(f"Results per Episode")
    plt.plot(range(1, env.episodes + 1), total_rewards_per_episode, color='blue', label='Total rewards per episode')
    plt.axhline(y=max(total_rewards_per_episode), color='r', linestyle='-', label='Max total reward')
    eps_graph = [max(total_rewards_per_episode) * x for x in epsilons]
    plt.plot(range(1, env.episodes + 1), eps_graph, color='g', linestyle='-', label='Epsilon')
    plt.legend()
    plt.xlabel("Episode")
    plt.xlim((1, env.episodes))
    plt.ylim((min(total_rewards_per_episode), 1.1 * max(total_rewards_per_episode)))
    plt.title(f"Results per Episode")
    fig.savefig(f"{config.figures_folder}/Last - total rewards and epsilon.png")

    print(global_vars_to_print)

    print('(Reinforcement) ================> Main Ended')
import os

class GlobalsHolder:
    def __init__(self, config):
        self.net = None
        self.cli = None
        self.network_spec = {}
        self.ddos_flooding_attacks = {}
        self.ditg_flows = {}
        self.ditg_directory = '/home/mininet-user/D-ITG-2.8.1-r1023-src/D-ITG-2.8.1-r1023/bin'
        self.network_dir = os.path.dirname(os.path.abspath(__file__))
        self.mhddos_start_path = '/home/mininet-user/MHDDoS/start.py'
        self.tmp_dir = os.path.dirname(os.path.abspath(__file__)) + "/../reinforcement/tmp"
        self.servers = []
        if not (config['servers'] is None or config['servers'] == ''):
            self.servers = config['servers'].lstrip("[").rstrip("]").split(',')
        self.attackers = []
        if not (config['attackers'] is None or config['attackers'] == ''):
            self.attackers = config['attackers'].lstrip("[").rstrip("]").split(',')
        self.manual_receivers = config['manuel_receivers']
        self.testing_host = config['testing_host']
        self.ditg_receivers = []

def init(config):
    global GLOBALS
    GLOBALS = GlobalsHolder(config)
    print("--> init called")

def get_host_switch_turn_on_link_command(host_ip, connected_switch, switch_port):
    return f'ovs-ofctl add-flow {connected_switch} ip,priority=2,nw_dst={host_ip},actions=output:{switch_port}'

def get_host_switch_turn_off_link_command(host_ip, connected_switch):
    return f'ovs-ofctl --strict del-flows {connected_switch} ip,priority=2,nw_dst={host_ip}'

def get_host_status(host_name):
    global GLOBALS
    return GLOBALS.network_spec['hosts'][host_name]
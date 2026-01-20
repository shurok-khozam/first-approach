# Flask
import os

from flask import Flask
import threading
from mininet.term import makeTerm
import Shared as shared
from decimal import Decimal

app = Flask(__name__)


# Flask routes
@app.route("/")
def mininet_network_up_page():
    return "<p>Network is up!</p>"

@app.route("/get-host-names")
def get_host_names():
    global GLOBALS
    hosts = []
    for key in GLOBALS.network_spec['hosts']:
        hosts.append(key)
    return hosts

@app.route("/get-switches-interfaces")
def get_switches_interfaces():
    global GLOBALS
    hosts = []
    for key in GLOBALS.network_spec['hosts']:
        host_spec = shared.get_host_status(key)
        hosts.append(f'{host_spec["connected-switch"]}-eth{host_spec["switch-port"]}')
    return hosts

@app.route("/host-ip/<host_name>")
def get_ip_by_host_name(host_name):
    global GLOBALS
    try:
        return GLOBALS.net[host_name].IP()
    except:
        return 'UNKNOWN'

@app.route("/host-status/<host_name>")
def get_host_status(host_name):
    global GLOBALS
    return shared.get_host_status(host_name)

@app.route("/host-status-connected/<host_name>")
def get_host_status_connected(host_name):
    global GLOBALS
    return str(shared.get_host_status(host_name)['connected'])

@app.route("/change-host-status/<host_name>")
def change_host_status(host_name):
    global GLOBALS
    host_status = get_host_status(host_name)

    host_ip = host_status['ip']
    connected_switch = host_status['connected-switch']
    connected= host_status['connected']
    switch_port = host_status['switch-port']
    turned_on = False
    if connected:
        turned_on = False
        GLOBALS.net[connected_switch].cmd(shared.get_host_switch_turn_off_link_command(host_ip, connected_switch))
        GLOBALS.network_spec['hosts'][host_name]['connected']= turned_on
    else:
        turned_on = True
        GLOBALS.net[connected_switch].cmd(shared.get_host_switch_turn_on_link_command(host_ip, connected_switch, switch_port))
        GLOBALS.network_spec['hosts'][host_name]['connected'] = turned_on
    if turned_on:
        return f'the link of {host_name} is turned on successfully'
    else:
        return f'the link of {host_name} is turned off successfully'

@app.route("/start-ddos-flooding/<attacker_host>/<victim_host>/<attack_type>")
def start_ddos_flooding_attack(attacker_host, victim_host, attack_type):
    global GLOBALS
    host_status = get_host_status(victim_host)
    victim_ip = host_status['ip']
    terminal_name = f'ddos-flooding-{attacker_host}-{victim_host}'
    terminal = makeTerm(GLOBALS.net[attacker_host], title=terminal_name, cmd=f"python3 {GLOBALS.network_dir}/ScapyFlooding.py -ip {victim_ip} -p 8999 -att {attack_type}")
    GLOBALS.net.terms += terminal
    GLOBALS.ddos_flooding_attacks[terminal_name] = terminal
    log = f"Starting attack --> Attacker: {attacker_host} --> Victim: {victim_host}"
    print(f'(Network) ==> {log}')
    return log

@app.route("/stop-ddos-flooding/<attacker_host>/<victim_host>")
def stop_ddos_flooding_attack(attacker_host, victim_host):
    global GLOBALS
    terminal_name = f'ddos-flooding-{attacker_host}-{victim_host}'
    terminal = GLOBALS.ddos_flooding_attacks[terminal_name][0]
    terminal.terminate()
    GLOBALS.net.terms.remove(terminal)
    del GLOBALS.ddos_flooding_attacks[terminal_name]
    log = f"Stopping attack --> Attacker: {attacker_host} --> Victim: {victim_host}"
    print(f'(Network) ==> {log}')
    return log

@app.route("/start-mhddos/<attacker_host>/<victim_host>/<attack_type>")
def start_mhddos_attack(attacker_host, victim_host, attack_type):
    global GLOBALS
    host_status = get_host_status(victim_host)
    victim_ip = host_status['ip']
    terminal_name = f'mhddos-{attacker_host}-{victim_host}'
    terminal = makeTerm(GLOBALS.net[attacker_host], title=terminal_name, cmd=f"python3 {GLOBALS.mhddos_start_path} {attack_type} {victim_ip}:8999 75 30000")
    GLOBALS.net.terms += terminal
    GLOBALS.ddos_flooding_attacks[terminal_name] = terminal
    log = f"Starting attack --> Attacker: {attacker_host} --> Victim: {victim_host}"
    print(f'(Network) ==> {log}')
    return log

@app.route("/stop-mhddos/<attacker_host>/<victim_host>")
def stop_mhddos_attack(attacker_host, victim_host):
    global GLOBALS
    terminal_name = f'mhddos-{attacker_host}-{victim_host}'
    terminal = GLOBALS.ddos_flooding_attacks[terminal_name][0]
    terminal.terminate()
    GLOBALS.net.terms.remove(terminal)
    del GLOBALS.ddos_flooding_attacks[terminal_name]
    log = f"Stopping attack --> Attacker: {attacker_host} --> Victim: {victim_host}"
    print(f'(Network) ==> {log}')
    return log

@app.route("/get-host-interface-statistics/<host_name>")
def get_host_interface_statistics(host_name):
    global GLOBALS
    host_status = get_host_status(host_name)
    # for example: interface is s2-eth3, where s2 is the switch, 3 is the port
    interface = f"{host_status['connected-switch']}-eth{host_status['switch-port']}"
    return GLOBALS.net[host_status['connected-switch']].cmd(f'ovs-vsctl get interface {interface} statistics')

@app.route("/start-ditg-flow/<source_host>/<destination_host>/<duration_ms>")
def start_ditg_flow(source_host, destination_host, duration_ms):
    global GLOBALS
    # Start the process in a different thread
    thread = threading.Thread(target=start_ditg_flow_thread, args=(source_host, destination_host, duration_ms,), daemon=True)
    thread.start()
    log = f"Starting flow --> Sender: {source_host} --> Receiver: {destination_host}"
    print(f'(Network) ==> {log}')
    return log

def start_ditg_flow_thread(source_host, destination_host, duration_ms):
    global GLOBALS
    destination_host_status = get_host_status(destination_host)

    # Terminal names
    source_terminal_name = f'ditg-flow-{source_host}-{destination_host}-src'

    # Creating terminals
    # sleep is added in order for the sender to wait the receiver to be started
    source_terminal = makeTerm(GLOBALS.net[source_host], title=source_terminal_name,
                               cmd=f"{GLOBALS.ditg_directory}/ITGSend -T TCP -a {destination_host_status['ip']} -t {duration_ms}")

    # Adding terminals to Mininet
    GLOBALS.net.terms += source_terminal

    # Adding terminals to Global dictionary
    GLOBALS.ditg_flows[source_terminal_name] = source_terminal

    # Wait for the flow to be sent
    source_terminal[0].wait()

    # remove entries from the dict
    if source_terminal[0] in GLOBALS.net.terms:
        GLOBALS.net.terms.remove(source_terminal[0])
    if source_terminal_name in GLOBALS.ditg_flows:
        del GLOBALS.ditg_flows[source_terminal_name]

@app.route("/stop-all-ditg-flows")
def stop_all_ditg_flows():
    global GLOBALS
    keys = [key for key in GLOBALS.ditg_flows.keys()]
    for source_terminal_name in keys:
        terminal = GLOBALS.ditg_flows[source_terminal_name][0]
        if terminal in GLOBALS.net.terms:
            GLOBALS.net.terms.remove(terminal)
            print(f'(Network) ==> removing xterm {source_terminal_name}')
        if source_terminal_name in GLOBALS.ditg_flows:
            terminal.terminate()
            del GLOBALS.ditg_flows[source_terminal_name]
            print(f'(Network) ==> deleting dict {source_terminal_name}')
    print(f'(Network) ==> Stopped all DITG flows')
    return f"Stopped all DITG flows"

@app.route("/reset-ditg-receivers")
def reset_ditg_receivers():
    global GLOBALS

    for terminal_wrapper in GLOBALS.ditg_receivers:
        terminal = terminal_wrapper[0]
        terminal.terminate()
        GLOBALS.net.terms.remove(terminal)
    GLOBALS.ditg_receivers = []

    for host_name in GLOBALS.servers:
        # Creating DITG Receiver in Host -a {shared.get_host_status(host_name)['ip']}
        try:
            os.remove(f"{GLOBALS.tmp_dir}/ITGRecv.log")
        except FileNotFoundError:
            pass
        terminal = makeTerm(GLOBALS.net[host_name], title=f"Host {host_name} DITG-Receiver",
                                      cmd=f"nice -n -20 {GLOBALS.ditg_directory}/ITGRecv -l {GLOBALS.tmp_dir}/ITGRecv.log")
        GLOBALS.net.terms += terminal
        GLOBALS.ditg_receivers.append(terminal)

    log = f"Resetting DITG for hosts: {GLOBALS.servers}"
    print(f'(Network) ==> {log}')
    return log

@app.route("/get-host-bw/<host>")
def get_host_bw(host):
    return {'bw': get_host_status(host)['bw']}
@app.route("/increase-host-bw/<host>/<change>")
def increase_host_bw(host, change):
    global GLOBALS

    host_spec = get_host_status(host)
    current_bw = host_spec['bw']
    new_bw = Decimal(current_bw) + Decimal(change)
    GLOBALS.network_spec['hosts'][host]['bw'] = new_bw

    host_interface = f'{host}-eth0'
    GLOBALS.net[host].intf(host_interface).config(bw=new_bw, smooth_change=False)

    switch_name = host_spec['connected-switch']
    switch_interface = f'{switch_name}-eth{host_spec["switch-port"]}'
    GLOBALS.net[switch_name].intf(switch_interface).config(bw=new_bw, smooth_change=False)
    print(f'(Network) ==> Increased bandwidth of {host} to {new_bw}')
    return 'Increased'

@app.route("/decrease-host-bw/<host>/<change>")
def decrease_host_bw(host, change):
    global GLOBALS

    host_spec = get_host_status(host)
    current_bw = Decimal(host_spec['bw'])
    new_bw = current_bw - Decimal(change)
    GLOBALS.network_spec['hosts'][host]['bw'] = new_bw

    host_interface = f'{host}-eth0'
    GLOBALS.net[host].intf(host_interface).config(bw=new_bw, smooth_change=False)

    switch_name = host_spec['connected-switch']
    switch_interface = f'{switch_name}-eth{host_spec["switch-port"]}'
    GLOBALS.net[switch_name].intf(switch_interface).config(bw=new_bw, smooth_change=False)
    print(f'(Network) ==> Decreased bandwidth of {host} to {new_bw}')
    return 'Decreased'

def run_flask_thread():
    port = 5000
    app.run(debug=False, port=port)

def run_flask(_GLOBALS):
    global GLOBALS
    GLOBALS = _GLOBALS
    flask_thread = threading.Thread(target=run_flask_thread, daemon=True)
    flask_thread.start()
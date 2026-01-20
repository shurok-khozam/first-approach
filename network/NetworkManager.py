# Mininet
from mininet.link import TCLink
from mininet.net import Mininet
from mininet.node import Controller, OVSSwitch, CPULimitedHost
from mininet.term import makeTerm
from mininet.topo import Topo
from mininet.cli import CLI
from mininet.log import setLogLevel, info
import random
from decimal import Decimal
import subprocess

class NetworkTopo( Topo ):

    """
                    h99
                    |
                ----s1----
               |         |
            --s2--    --s3--
           |     |   |     |
          h1    h2  h3    h4

    """

    def generate_host_cpu(self, host):
        global GLOBALS
        if host in GLOBALS.servers:
            return 3
        elif host in GLOBALS.attackers:
            return 3
        else:
            return 1

    def generate_host_bw(self, host):
        global GLOBALS
        if host in GLOBALS.servers:
            return 3.1
        elif host in GLOBALS.attackers:
            return 3.1
        else:
            r = float((Decimal(random.randint(0, 5)) * Decimal('0.3')) + Decimal('0.1')) # 0.1
            info(f"*** Init host {host} with bw = {r}  ***\n")
            return r

    def build( self, **_opts ):
        global GLOBALS
        info( "*** Creating switches\n" )
        s1 = self.addSwitch('s1')
        s2 = self.addSwitch('s2')
        s3 = self.addSwitch('s3')

        GLOBALS.network_spec['switches'] = ['s1', 's2', 's3']


        info("*** Creating  Routers\n")

        info( "*** Creating hosts\n" )

        h1 = self.addHost('h1', ip="10.0.1.1/16", cpu=self.generate_host_cpu('h1'))
        h2 = self.addHost('h2', ip="10.0.1.2/16", cpu=self.generate_host_cpu('h2'))
        h3 = self.addHost('h3', ip="10.0.1.3/16", cpu=self.generate_host_cpu('h3'))
        h4 = self.addHost('h4', ip="10.0.1.4/16", cpu=self.generate_host_cpu('h4'))
        h99 = self.addHost('h99', ip="10.0.1.99/16", cpu=self.generate_host_cpu('h99'))

        GLOBALS.network_spec['hosts'] = {
            'h1':{
                'ip':'10.0.1.1',
                'connected-switch': 's2',
                'switch-port': '2',
                'connected': False,
                'bw': f'{self.generate_host_bw("h1")}'
            },
            'h2': {
                'ip': '10.0.1.2',
                'connected-switch': 's2',
                'switch-port': '3',
                'connected': False,
                'bw': f'{self.generate_host_bw("h2")}'
            },
            'h3': {
                'ip': '10.0.1.3',
                'connected-switch': 's3',
                'switch-port': '2',
                'connected': False,
                'bw': f'{self.generate_host_bw("h3")}'
            },
            'h4': {
                'ip': '10.0.1.4',
                'connected-switch': 's3',
                'switch-port': '3',
                'connected': False,
                'bw': f'{self.generate_host_bw("h4")}'
            },
            'h99': {
                'ip': '10.0.1.99',
                'connected-switch': 's1',
                'switch-port': '3',
                'connected': False,
                'bw': f'{self.generate_host_bw("h99")}'
            }
        }


        hosts2 = [h1, h2]
        hosts3 = [h3, h4]

        info( "*** Creating links\n")

        max_queue_size = 10000000

        self.addLink(s2, s1, intfName2='s1-eth1', bw=6, max_queue_size=max_queue_size)
        self.addLink(s3, s1, intfName2='s1-eth2', bw=6, max_queue_size=max_queue_size)

        self.addLink(s2, h1, intfName2='h1-eth0', params2={'ip': "10.0.1.1/16"}, bw=float(GLOBALS.network_spec['hosts']['h1']['bw']), max_queue_size=max_queue_size)
        self.addLink(s2, h2, intfName2='h2-eth0', params2={'ip': "10.0.1.2/16"}, bw=float(GLOBALS.network_spec['hosts']['h2']['bw']), max_queue_size=max_queue_size)
        self.addLink(s3, h3, intfName2='h3-eth0', params2={'ip': "10.0.1.3/16"}, bw=float(GLOBALS.network_spec['hosts']['h3']['bw']), max_queue_size=max_queue_size)
        self.addLink(s3, h4, intfName2='h4-eth0', params2={'ip': "10.0.1.4/16"}, bw=float(GLOBALS.network_spec['hosts']['h4']['bw']), max_queue_size=max_queue_size)

        self.addLink(s1, h99, intfName2='h99-eth0', params2={'ip': "10.0.1.99/16"}, bw=self.generate_host_bw('h99'))

def run_mininet(_GLOBALS):
    global GLOBALS
    GLOBALS = _GLOBALS

    # Clean Mininet context
    process = subprocess.Popen("mn -c", shell=True, stdout=subprocess.PIPE)
    process.wait()

    topo = NetworkTopo()
    GLOBALS.net = Mininet(topo=topo, controller=Controller, switch=OVSSwitch, waitConnected=True, link=TCLink, host=CPULimitedHost)

    # Create a NAT network connected to s1 (first created switch)
    GLOBALS.net.addNAT().configDefault()

    GLOBALS.net.start()

    info("*** Testing network\n")
    # GLOBALS.net.pingAll()

    currnt_switch = "s2"
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl del-flows {currnt_switch}'))
    # h1
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.1,actions=output:2'))
    # h2
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.2,actions=output:3'))
    # h3
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.3,actions=output:1'))
    # h4
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.4,actions=output:1'))
    # h99
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.99,actions=output:1'))
    # nat
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=8.8.8.8,actions=output:1'))
    # drop
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=1,actions=drop'))

    currnt_switch = "s1"
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl del-flows {currnt_switch}'))
    # h1
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.1,actions=output:1'))
    # h2
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.2,actions=output:1'))
    # h3
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.3,actions=output:2'))
    # h4
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.4,actions=output:2'))
    # h99
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.99,actions=output:3'))
    # nat
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=8.8.8.8,actions=output:4'))
    # drop
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=1,actions=drop'))

    currnt_switch = "s3"
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl del-flows {currnt_switch}'))
    # h1
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.1,actions=output:1'))
    # h2
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.2,actions=output:1'))
    # h2
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.3,actions=output:2'))
    # h4
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.4,actions=output:3'))
    # info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=65535,ip_src=10.0.1.4,actions=drop'))
    # info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=65535,ip_dst=10.0.1.4,actions=drop'))
    # h99
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=10.0.1.99,actions=output:1'))
    # nat
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=2,nw_dst=8.8.8.8,actions=output:1'))
    # drop
    info(GLOBALS.net[currnt_switch].cmd(f'ovs-ofctl add-flow {currnt_switch} ip,priority=1,actions=drop'))

    for i in range(1, 5):
        host_name = f'h{i}'
        GLOBALS.network_spec['hosts'][host_name]['connected'] = True
        # Creating HTTP server in Host
        # info(GLOBALS.net[host_name].cmd('python3 -m http.server 80 &'))
        if not GLOBALS.manual_receivers:
            # Creating DITG Receiver in Host -a {shared.get_host_status(host_name)['ip']}
            terminal = makeTerm(GLOBALS.net[host_name], title=f"Host {host_name} DITG-Receiver",
                                cmd=f"nice -n -20 {GLOBALS.ditg_directory}/ITGRecv")
            GLOBALS.net.terms += terminal
            GLOBALS.ditg_receivers.append(terminal)

    if GLOBALS.testing_host:
        terminal = makeTerm(GLOBALS.net['h99'], title = "Host 99 for testing")
        GLOBALS.net.terms += terminal

    info( "*** Running CLI\n" )
    GLOBALS.cli = CLI( GLOBALS.net )

    info( "*** Stopping network\n" )
    GLOBALS.net.stop()
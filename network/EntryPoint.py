from mininet.log import setLogLevel
import Shared as shared
import ApiManager as apiMgr
import NetworkManager as netMgr
import argparse

if __name__ == '__main__':
    setLogLevel( 'info' )  # for CLI output
    parser = argparse.ArgumentParser(description="Mininet Network",
                                     formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("-s", "--servers", help="Server hosts names. E.g: [h1]", required=False)
    parser.add_argument("-a", "--attackers", help="Attacker hosts names. E.g: [h1]", required=False)
    parser.add_argument("-mr", "--manuel-receivers", action="store_true", help="Whether to start DITG receivers only on manual request")
    parser.add_argument("-th", "--testing-host", action="store_true", help="Whether to start testing host")
    config = vars(parser.parse_args())
    shared.init(config)
    apiMgr.run_flask(shared.GLOBALS)
    netMgr.run_mininet(shared.GLOBALS)
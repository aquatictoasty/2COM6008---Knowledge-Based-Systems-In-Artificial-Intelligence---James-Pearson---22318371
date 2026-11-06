"""production rules and diagnosis descriptions for home internet faults."""

RULES = [{'id': 'R01',
  'diagnosis': 'router_fault',
  'conditions': {'router_power': False},
  'explanation': 'The router has no power lights.',
  'sources': ['F001', 'F098']},
 {'id': 'R02',
  'diagnosis': 'router_fault',
  'conditions': {'router_power': True,
                 'internet_light': 'abnormal',
                 'broadband_light': 'normal',
                 'modem_ont_light': 'normal'},
  'explanation': 'The broadband light and separate modem or fibre box look normal, but the '
                 "router's internet light does not.",
  'sources': ['F037', 'F042', 'F044', 'F045', 'F072', 'F078']},
 {'id': 'R03',
  'diagnosis': 'router_fault',
  'conditions': {'cables_secure': False},
  'explanation': 'A cable between the incoming socket or fibre equipment and the router may be '
                 'loose.',
  'sources': ['F072']},
 {'id': 'R04',
  'diagnosis': 'router_fault',
  'conditions': {'restart_fixed': True},
  'explanation': 'The connection returned after a router restart. This is consistent with a '
                 'temporary local equipment or session problem, but does not prove hardware '
                 'failure.',
  'sources': ['F003', 'F016', 'F076', 'F093']},
 {'id': 'R05',
  'diagnosis': 'line_fault',
  'conditions': {'broadband_light': 'abnormal'},
  'explanation': "The router's broadband or DSL light is abnormal.",
  'sources': ['F073', 'F074', 'F084']},
 {'id': 'R06',
  'diagnosis': 'line_fault',
  'conditions': {'ont_los_light': 'red_or_off'},
  'explanation': "The fibre box's LOS light is red or off.",
  'sources': ['F077', 'F078']},
 {'id': 'R07',
  'diagnosis': 'line_fault',
  'conditions': {'dial_tone_ok': False},
  'explanation': 'The landline has no clear dial tone or has noticeable noise.',
  'sources': ['F092']},
 {'id': 'R08',
  'diagnosis': 'line_fault',
  'conditions': {'microfilter_fitted': False},
  'explanation': 'A required microfilter is missing where one is needed.',
  'sources': ['F026']},
 {'id': 'R09',
  'diagnosis': 'isp_outage',
  'conditions': {'outage_page': True},
  'explanation': "The provider's status page reports an outage.",
  'sources': ['F007', 'F100']},
 {'id': 'R10',
  'diagnosis': 'isp_outage',
  'conditions': {'device_scope': 'all_devices', 'wired_works': False, 'outage_page': False},
  'explanation': 'Every device is affected and the wired connection also fails, although the '
                 "provider's status page does not list an outage. This is only a possible wider "
                 'provider problem.',
  'sources': ['F068', 'F009']},
 {'id': 'R11',
  'diagnosis': 'isp_outage',
  'conditions': {'outage_reports_present': True},
  'explanation': 'Outage-checking services show similar reports from other customers. This '
                 'supports, but does not confirm, a wider provider problem.',
  'sources': ['F124', 'F069']},
 {'id': 'R12',
  'diagnosis': 'account_issue',
  'conditions': {'account_overdue': True},
  'explanation': 'The account may be overdue.',
  'sources': ['F071']},
 {'id': 'R13',
  'derive': 'single_device_scope',
  'derive_value': True,
  'conditions': {'device_scope': 'one_device'},
  'explanation': 'Only one device is affected. This narrows the problem to a single-device case '
                 'but is not enough by itself to diagnose a device fault.',
  'sources': ['F023']},
 {'id': 'R14',
  'diagnosis': 'device_fault',
  'conditions': {'single_device_scope': True, 'device_fails_elsewhere': True},
  'explanation': 'Only one device is affected and that same device also fails on other Wi-Fi '
                 'networks. Together, these observations support a device-side problem.',
  'sources': ['F123']},
 {'id': 'R15',
  'diagnosis': 'wifi_problem',
  'conditions': {'wireless_path_problem': True, 'device_far': True},
  'explanation': 'The wired connection works but the affected device is far from the router or '
                 'obstructed.',
  'sources': ['F018', 'F079']},
 {'id': 'R16',
  'diagnosis': 'wifi_problem',
  'conditions': {'wireless_path_problem': True, 'device_scope': 'all_devices'},
  'explanation': 'The wired connection works but Wi-Fi fails across all devices tested.',
  'sources': ['F079', 'F088', 'F101', 'F102']},
 {'id': 'R17',
  'diagnosis': 'congestion',
  'conditions': {'slowdown_during_heavy_use': True},
  'explanation': 'The slowdown occurs while another device is using a large amount of bandwidth. '
                 'This supports congestion as a possible contributor, but does not prove it is the '
                 'only cause.',
  'sources': ['F002', 'F004']},
 {'id': 'R18',
  'diagnosis': 'congestion',
  'conditions': {'peak_time_slowdown': True, 'slowdown_during_heavy_use': True},
  'explanation': 'The slowdown follows a regular peak-time pattern and coincides with heavy household '
                 'use. Together, these observations support possible congestion, but do not distinguish '
                 'household congestion from provider-side loading.',
  'sources': ['F002', 'F004', 'F087']},
 {'id': 'R19',
  'diagnosis': 'wrong_password',
  'conditions': {'wifi_password': 'fails_every_time'},
  'explanation': 'The Wi-Fi password is rejected each time the device tries to connect.',
  'sources': ['F118', 'F119']},
 {'id': 'R20',
  'diagnosis': 'wrong_password',
  'conditions': {'wifi_password': 'wont_autorejoin'},
  'explanation': 'The device previously connected but no longer rejoins automatically. Check whether '
                 'Auto-Join is enabled and refresh the saved network settings; this symptom alone does '
                 'not show that the Wi-Fi password is wrong.',
  'sources': ['F125']},
 {'id': 'R21',
  'diagnosis': 'line_fault',
  'conditions': {'dsl_sync_drops': True, 'restart_fixed': False},
  'explanation': 'The broadband connection repeatedly loses DSL/WAN synchronisation and restarting '
                 'or replacing the router did not resolve it. This supports a line-side fault that '
                 'needs provider testing.',
  'sources': ['F073', 'F084']},
 {'id': 'R23',
  'diagnosis': 'wifi_problem',
  'conditions': {'wireless_path_problem': True, 'nearby_interference': True},
  'explanation': 'The wired connection works, Wi-Fi does not, and nearby household electronics may '
                 'be interfering with the wireless signal.',
  'sources': ['F020', 'F079']},
 {'id': 'R24',
  'diagnosis': 'router_fault',
  'conditions': {'separate_modem_restart_fixed': True},
  'explanation': 'Restarting the separate modem restored the connection.',
  'sources': ['F096']},
 {'id': 'R25',
  'derive': 'wireless_path_problem',
  'derive_value': True,
  'conditions': {'wired_works': True, 'wifi_works': False},
  'explanation': 'The wired connection works while Wi-Fi does not, so the problem may be on the '
                 'wireless side.',
  'sources': ['F079']}]

DIAGNOSES = {'router_fault': {'name': 'Router or modem problem',
                  'description': 'The evidence points to the router, modem or its local '
                                 'connections.',
                  'advice': 'Check the power and cables, then restart the router and any separate '
                            'modem or fibre box.'},
 'line_fault': {'name': 'Broadband line or fibre problem',
                'description': 'The evidence suggests a problem with the line or fibre connection '
                               'coming into the property.',
                'advice': 'Check the socket and filters where relevant. For fibre, check the ONT '
                          'lights. Contact the provider if the warning remains.'},
 'isp_outage': {'name': 'Provider outage',
                'description': "The evidence suggests a wider problem with the internet provider's "
                               'service.',
                'advice': "Check the provider's status page using mobile data and report the "
                          'problem if it is not listed.'},
 'account_issue': {'name': 'Account issue',
                   'description': 'The account may be overdue and the provider may have restricted '
                                  'the service.',
                   'advice': 'Check the latest bill and account status, then contact the provider '
                             'if the service appears to be restricted incorrectly.'},
 'device_fault': {'name': 'Device problem',
                  'description': 'The same device also fails on other Wi-Fi networks, which '
                                 'supports a device-side problem. A fault affecting only one '
                                 'device is not enough by itself to establish this diagnosis.',
                  'advice': 'Restart the affected device, install available updates and check its '
                            'network settings.'},
 'wifi_problem': {'name': 'Wi-Fi signal or wireless problem',
                  'description': 'The wired connection works but the wireless connection does not. '
                                 'Distance, obstacles or local interference may be involved.',
                  'advice': 'Try the device nearer the router, move the router into an open '
                            'position, and check the wireless channel if the problem continues.'},
 'congestion': {'name': 'Network congestion',
                'description': 'The connection may be slowed by heavy use or by a regular busy '
                               'period.',
                'advice': 'Pause large downloads or streams and compare performance when fewer '
                          'devices are using the connection.'},
 'wrong_password': {'name': 'Wi-Fi authentication or saved-network settings problem',
                    'description': 'Repeated password rejection or failure to rejoin a known network '
                                   'may indicate an authentication or stored-network settings problem. '
                                   'Auto-Join settings can prevent automatic reconnection without the '
                                   'password itself being incorrect.',
                    'advice': 'If the password is rejected, check the current Wi-Fi key carefully. '
                              'If the device no longer rejoins automatically, check Auto-Join and '
                              'forget and rejoin the network to refresh its saved settings.'}}

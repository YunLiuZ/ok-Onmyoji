import logging
import os


PC_WINDOW_NAME = '阴阳师-MuMu模拟器专版（上次窗口）'


def resolve_pc_launcher(path):
    if not path or os.path.basename(path).lower() != 'onmyoji.exe':
        return path
    launcher = os.path.join(os.path.dirname(os.path.dirname(path)), 'Launch.exe')
    if os.path.isfile(launcher):
        logging.getLogger('ok').info(
            f'resolve PC game executable to launcher: {path} -> {launcher}'
        )
        return launcher
    return path


def update_pc_window(manager, devices, selected_imei, preferred_imei, exe_list, original_update):
    if devices:
        manager._replace_pc_devices(devices)
        if selected_imei is None and preferred_imei in devices:
            selected_imei = preferred_imei
        if (selected_imei is None
                and (not preferred_imei or preferred_imei.startswith('pc'))):
            selected_imei = next(iter(devices))
        if selected_imei:
            device = devices[selected_imei]
            if device.get('full_path'):
                manager.config['pc_full_path'] = device['full_path']
            if device.get('real_hwnd'):
                manager.config['selected_hwnd'] = device['real_hwnd']
            manager.config['preferred'] = selected_imei
        manager.config['selected_exe'] = exe_list
        return selected_imei

    original_update(manager)
    connected = any(
        device.get('connected')
        for key, device in manager.device_dict.items()
        if key == 'pc' or key.startswith('pc_')
    )
    if connected:
        return None

    manager._replace_pc_devices({
        'pc': {
            'address': '', 'imei': 'pc', 'device': 'windows', 'model': '',
            'nick': PC_WINDOW_NAME, 'width': 0, 'height': 0,
            'hwnd': PC_WINDOW_NAME, 'capture': 'windows', 'connected': False,
            'full_path': manager.config.get('pc_full_path') or '',
            'real_hwnd': 0, 'exe': exe_list,
        }
    })
    manager.config['selected_exe'] = exe_list
    if not preferred_imei or preferred_imei.startswith('pc'):
        manager.config['preferred'] = 'pc'
    return None

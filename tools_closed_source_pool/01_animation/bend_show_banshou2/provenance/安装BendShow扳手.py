# -*- coding: utf-8 -*-
"""The release ZIP places this drag-and-drop installer at its root."""
from base64 import b64decode
from binascii import Error as Base64Error
from hashlib import sha256
import json
from pathlib import Path
import os
import runpy
import sys
from tempfile import mkdtemp
from shutil import copy2, rmtree


MIN_MAYA_API_VERSION = 20220000
_RELEASE_PUBLIC_KEY = bytes.fromhex('04a9d1d918498913d06bec5343c60c0d8c1328fde500be5a3cbc493e40d28a44ccc3161efe13a90c532d509f42cdf9843f9383500d69c61e920be64a47ae753bf9')
_MANIFEST_CONTEXT = b'bendshow-installer-manifest-v1\0'
_READY = '.banshou2-ready'


def _filesystem_path(path):
    if os.name != 'nt' or str(path).startswith('\\\\?\\'):
        return path
    value = str(path)
    if value.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + value[2:])
    return Path('\\\\?\\' + value)


def _payload(package):
    required = (
        'tools/install_shelf.py', 'tools/start_banshou2.py',
        'icons/banshou2.png', 'src/banshou2/startup_plugins.py',
    )
    if any(not (package / name).is_file() for name in required):
        raise RuntimeError('请完整解压扳手2的 ZIP，再把「安装扳手2.py」拖入 Maya。')

    files = []
    for folder in ('tools', 'icons', 'src', 'plug-ins', 'vendor'):
        for path in (package / folder).rglob('*'):
            relative = path.relative_to(package)
            if path.is_file() and '__pycache__' not in relative.parts and path.suffix not in ('.pyc', '.pyo'):
                files.append(relative)
    return sorted(files, key=lambda relative: relative.as_posix())


def _digest(package, files):
    digest = sha256()
    for relative in files:
        content = sha256()
        with (package / relative).open('rb') as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b''):
                content.update(chunk)
        digest.update(relative.as_posix().encode('utf-8') + b'\0' + content.digest())
    return digest.hexdigest()


def _matches(destination, files, digest):
    return all((destination / name).is_file() for name in files) and _digest(destination, files) == digest


def _read_manifest(path):
    with path.open('rb') as stream:
        content = stream.read(2_000_001)
    if len(content) > 2_000_000:
        raise RuntimeError('扳手安装清单大小异常，请重新下载。')
    signature_path = path.with_suffix('.sig')
    if _RELEASE_PUBLIC_KEY is not None:
        try:
            with signature_path.open('rb') as stream:
                signature = b64decode(stream.read(89), validate=True)
            valid = verify_p256(_RELEASE_PUBLIC_KEY, signature, _MANIFEST_CONTEXT + content)
        except (OSError, Base64Error, ValueError):
            valid = False
        if not valid:
            raise RuntimeError('扳手安装包签名无效，请重新下载。')
    elif signature_path.exists():
        raise RuntimeError('安装入口与此包的签名不匹配，请重新完整解压。')
    return json.loads(content.decode('utf-8'))


def copy_installation(package, user_directory):
    package = _filesystem_path(package)
    manifest = package / '安装清单.json'
    if not manifest.is_file():
        raise RuntimeError('缺少扳手2安装清单，请重新下载或完整解压。')
    expected = _read_manifest(manifest)
    files = _payload(package)
    digest = _digest(package, files)
    if expected != {'files': [name.as_posix() for name in files], 'sha256': digest}:
        raise RuntimeError('扳手2的安装文件缺失或内容不符，请重新解压。')
    user_installations = user_directory / 'Banshou2' / 'packages'
    installations = _filesystem_path(user_installations)
    installations.mkdir(parents=True, exist_ok=True)
    identity = digest[:24]
    direct_prefix = identity + '-direct-'
    for destination in sorted(installations.glob(identity + '*')):
        if destination.name.startswith(direct_prefix) and not (destination / _READY).is_file():
            continue
        try:
            if _matches(destination, files, digest):
                return user_installations / destination.name
        except OSError:
            # A locked previous copy shouldn't block a fresh installation.
            continue

    # Some Windows configurations allow copying files here but deny renaming
    # a populated directory. Reserve a unique location and publish it only
    # after verification, so retries and concurrent installs ignore partial copies.
    destination = Path(mkdtemp(prefix=direct_prefix, dir=str(installations)))
    try:
        for relative in files:
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            copy2(str(package / relative), str(target))
        if not _matches(destination, files, digest):
            raise RuntimeError('安装文件校验失败，请重新解压后再试。')
        (destination / _READY).touch(exist_ok=False)
    except BaseException:
        # This path belongs to this attempt alone. If Windows also refuses
        # cleanup, leaving it without the marker keeps it out of later launches.
        rmtree(destination, ignore_errors=True)
        raise
    return user_installations / destination.name


def onMayaDroppedPythonFile(*unused):
    from maya import cmds

    try:
        if cmds.about(apiVersion=True) < MIN_MAYA_API_VERSION:
            raise RuntimeError('扳手2需要 Maya 2022 或更高版本。')
        package = Path(__file__).resolve().parent
        user_directory = Path(cmds.internalVar(userAppDir=True)).resolve()
        installed = copy_installation(package, user_directory)
        installer = installed / 'tools' / 'install_shelf.py'
        result = runpy.run_path(str(installer))['install']()
        return dict(result, installed_directory=str(installed))
    except Exception as error:
        cmds.warning('扳手2安装没有完成。' + str(error))
        return False
    finally:
        # Maya imports a dropped file by basename. Its next drop must read the new folder.
        module = sys.modules.get(__name__)
        if getattr(module, '__dict__', None) is globals():
            sys.modules.pop(__name__, None)


"""Open the current Windows user's non-exportable Bend Show device key."""

import ctypes as c
from hashlib import sha256
import os
import struct


KEY_NAME = 'Bend Show device P256 v1'
HANDLE, DWORD, PTR = c.c_void_p, c.c_ulong, c.c_void_p
TEXT = c.c_wchar_p


def _check(status):
    if status:
        raise OSError('Windows 设备密钥操作失败（0x{:08x}）'.format(status & 0xffffffff))


def verify_p256(public_key, signature, message):
    if len(public_key) != 65 or public_key[0] != 4 or len(signature) != 64:
        return False
    dll = c.WinDLL('bcrypt.dll')
    api = (
        ('OpenAlgorithmProvider', c.POINTER(HANDLE), TEXT, TEXT, DWORD),
        ('ImportKeyPair', HANDLE, HANDLE, TEXT, c.POINTER(HANDLE), PTR, DWORD, DWORD),
        ('VerifySignature', HANDLE, PTR, PTR, DWORD, PTR, DWORD, DWORD),
        ('DestroyKey', HANDLE),
        ('CloseAlgorithmProvider', HANDLE, DWORD),
    )
    for method, *arguments in api:
        call = getattr(dll, 'BCrypt' + method)
        call.argtypes = arguments
        call.restype = c.c_long
    provider, key = HANDLE(), HANDLE()
    _check(dll.BCryptOpenAlgorithmProvider(c.byref(provider), 'ECDSA_P256', None, 0))
    try:
        blob = struct.pack('<4sI', b'ECS1', 32) + public_key[1:]
        if dll.BCryptImportKeyPair(provider, None, 'ECCPUBLICBLOB', c.byref(key), blob, len(blob), 0):
            return False
        digest = sha256(message).digest()
        return dll.BCryptVerifySignature(key, None, digest, len(digest), signature, len(signature), 0) == 0
    finally:
        if key:
            dll.BCryptDestroyKey(key)
        dll.BCryptCloseAlgorithmProvider(provider, 0)


class DeviceKey:
    def __init__(self, name=KEY_NAME):
        if os.name != 'nt':
            raise OSError('当前账号测试包使用 Windows 设备密钥。')
        self.name = name
        self.provider = HANDLE()
        self.key = HANDLE()
        dll = c.WinDLL('ncrypt.dll')
        api = (
            ('OpenStorageProvider', c.POINTER(HANDLE), TEXT, DWORD),
            ('OpenKey', HANDLE, c.POINTER(HANDLE), TEXT, DWORD, DWORD),
            ('CreatePersistedKey', HANDLE, c.POINTER(HANDLE), TEXT, TEXT, DWORD, DWORD),
            ('FinalizeKey', HANDLE, DWORD),
            ('ExportKey', HANDLE, HANDLE, TEXT, PTR, PTR, DWORD, c.POINTER(DWORD), DWORD),
            ('SignHash', HANDLE, PTR, PTR, DWORD, PTR, DWORD, c.POINTER(DWORD), DWORD),
            ('FreeObject', HANDLE),
        )
        for method, *arguments in api:
            call = getattr(dll, 'NCrypt' + method)
            call.argtypes = arguments
            call.restype = c.c_long
            setattr(self, '_' + method, call)

    def __enter__(self):
        _check(self._OpenStorageProvider(c.byref(self.provider), 'Microsoft Software Key Storage Provider', 0))
        try:
            status = self._OpenKey(self.provider, c.byref(self.key), self.name, 0, 0)
            if status & 0xffffffff == 0x80090016:
                status = self._CreatePersistedKey(self.provider, c.byref(self.key), 'ECDSA_P256', self.name, 0, 0)
                if status & 0xffffffff == 0x8009000f:
                    _check(self._OpenKey(self.provider, c.byref(self.key), self.name, 0, 0))
                else:
                    _check(status)
                    _check(self._FinalizeKey(self.key, 0))
            else:
                _check(status)
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, *_):
        if self.key:
            self._FreeObject(self.key)
            self.key = HANDLE()
        if self.provider:
            self._FreeObject(self.provider)
            self.provider = HANDLE()

    def public_key(self):
        length = DWORD()
        buffer = c.create_string_buffer(72)
        _check(self._ExportKey(self.key, None, 'ECCPUBLICBLOB', None, buffer, len(buffer), c.byref(length), 0))
        magic, size = struct.unpack_from('<4sI', buffer)
        if (magic, size, length.value) != (b'ECS1', 32, 72):
            raise OSError('设备公钥格式不符。')
        return b'\x04' + buffer.raw[8:]

    def sign(self, message):
        source = c.create_string_buffer(sha256(message).digest())
        signature = c.create_string_buffer(64)
        length = DWORD()
        _check(self._SignHash(self.key, None, source, 32, signature, len(signature), c.byref(length), 0))
        if length.value != 64:
            raise OSError('设备签名长度不符。')
        return signature.raw

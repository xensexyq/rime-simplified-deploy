"""Real librime smoke test using a temporary copy of an installed Rime Ice tree."""
import ctypes as C
import ctypes.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PACKAGE = Path(__file__).resolve().parents[1]
DEFAULT_RIME_ICE = Path.home() / '.local/share/fcitx5/rime'
RIME_ICE_SOURCE = Path(
    os.environ.get('RIME_ICE_TEST_DIR', DEFAULT_RIME_ICE)
).expanduser()


class Traits(C.Structure):
    _fields_ = [('data_size', C.c_int)] + [(name, C.c_char_p) for name in (
        'shared_data_dir',
        'user_data_dir',
        'distribution_name',
        'distribution_code_name',
        'distribution_version',
        'app_name',
    )] + [
        ('modules', C.c_void_p),
        ('min_log_level', C.c_int),
        ('log_dir', C.c_char_p),
        ('prebuilt_data_dir', C.c_char_p),
        ('staging_dir', C.c_char_p),
    ]


class Candidate(C.Structure):
    _fields_ = [
        ('text', C.c_char_p),
        ('comment', C.c_char_p),
        ('reserved', C.c_void_p),
    ]


class Commit(C.Structure):
    _fields_ = [('data_size', C.c_int), ('text', C.c_char_p)]


class Iterator(C.Structure):
    _fields_ = [
        ('ptr', C.c_void_p),
        ('index', C.c_int),
        ('candidate', Candidate),
    ]


def copy_ignore(_directory, names):
    ignored = {'build', 'sync', 'xense_local', 'installation.yaml', 'user.yaml'}
    return {
        name for name in names
        if name in ignored or name.endswith(('.userdb', '.custom.yaml')) or '.bak-' in name
    }


@unittest.skipUnless(
    shutil.which('rime_deployer')
    and (RIME_ICE_SOURCE / 'rime_ice.schema.yaml').exists()
    and ctypes.util.find_library('rime'),
    'requires librime and an installed Rime Ice tree',
)
class CandidateTests(unittest.TestCase):
    def test_real_rime_ice_candidates(self):
        with tempfile.TemporaryDirectory(prefix='rime-ice-candidates-') as tmp:
            user = Path(tmp) / 'rime'
            shutil.copytree(RIME_ICE_SOURCE, user, ignore=copy_ignore)
            result = subprocess.run(
                ['bash', str(PACKAGE / 'deploy.sh'), '--no-reload', '--set-default'],
                env=dict(
                    os.environ,
                    RIME_USER_DIR=str(user),
                    RIME_SHARED_DIR='/usr/share/rime-data',
                ),
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            lib = C.CDLL(ctypes.util.find_library('rime'))
            for name, args, returns in (
                ('RimeSetup', [C.POINTER(Traits)], None),
                ('RimeInitialize', [C.POINTER(Traits)], None),
                ('RimeFinalize', [], None),
                ('RimeCreateSession', [], C.c_size_t),
                ('RimeDestroySession', [C.c_size_t], C.c_int),
                ('RimeSelectSchema', [C.c_size_t, C.c_char_p], C.c_int),
                ('RimeSetOption', [C.c_size_t, C.c_char_p, C.c_int], None),
                ('RimeSelectCandidate', [C.c_size_t, C.c_size_t], C.c_int),
                ('RimeGetCommit', [C.c_size_t, C.POINTER(Commit)], C.c_int),
                ('RimeFreeCommit', [C.POINTER(Commit)], C.c_int),
                ('RimeClearComposition', [C.c_size_t], None),
                ('RimeSimulateKeySequence', [C.c_size_t, C.c_char_p], C.c_int),
                ('RimeCandidateListBegin', [C.c_size_t, C.POINTER(Iterator)], C.c_int),
                ('RimeCandidateListNext', [C.POINTER(Iterator)], C.c_int),
                ('RimeCandidateListEnd', [C.POINTER(Iterator)], None),
            ):
                function = getattr(lib, name)
                function.argtypes = args
                function.restype = returns

            traits = Traits()
            traits.data_size = C.sizeof(Traits) - C.sizeof(C.c_int)
            traits.shared_data_dir = b'/usr/share/rime-data'
            traits.user_data_dir = str(user).encode()
            traits.staging_dir = str(user / 'build').encode()
            traits.prebuilt_data_dir = b'/usr/share/rime-data/build'
            traits.app_name = b'rime.rime_ice_candidate_test'
            traits.min_log_level = 3
            traits.log_dir = tmp.encode()
            lib.RimeSetup(C.byref(traits))
            lib.RimeInitialize(C.byref(traits))
            session = lib.RimeCreateSession()
            try:
                self.assertTrue(lib.RimeSelectSchema(session, b'rime_ice'))

                def page(code):
                    lib.RimeClearComposition(session)
                    lib.RimeSimulateKeySequence(session, code.encode())
                    iterator, candidates = Iterator(), []
                    if lib.RimeCandidateListBegin(session, C.byref(iterator)):
                        try:
                            while len(candidates) < 9 and lib.RimeCandidateListNext(
                                    C.byref(iterator)):
                                candidates.append(iterator.candidate.text.decode())
                        finally:
                            lib.RimeCandidateListEnd(C.byref(iterator))
                    return candidates

                def choose(code, expected, *, by_number=False):
                    candidates = page(code)
                    self.assertEqual(candidates.count(expected), 1, candidates)
                    index = candidates.index(expected)
                    if by_number:
                        lib.RimeSimulateKeySequence(session, str(index + 1).encode())
                    else:
                        self.assertTrue(lib.RimeSelectCandidate(session, index))
                    commit = Commit(C.sizeof(Commit) - C.sizeof(C.c_int))
                    self.assertTrue(lib.RimeGetCommit(session, C.byref(commit)))
                    try:
                        self.assertEqual(commit.text.decode(), expected)
                    finally:
                        lib.RimeFreeCommit(C.byref(commit))

                for code, expected in [('women', '我们'), ('shi', '是'), ('ai', '爱')]:
                    self.assertEqual(page(code)[0], expected)
                self.assertIn('建', page('jian'))
                self.assertNotIn('积案', page('jian'))
                cases = {
                    'meiwenti': '没问题', 'mwt': '没问题', 'yyds': '永远的神',
                    'zsh': '早上好', 'sys': '四元数', 'ddd': '端到端',
                    'sbgb': '事半功倍', 'hualongdj': '画龙点睛',
                    'cqmyg': '床前明月光', 'chuangqian': '床前明月光',
                    'chuangqianminyueguang': '床前明月光', 'yqqlm': '欲穷千里目',
                    'shouyanbiaoding': '手眼标定', 'sybd': '手眼标定',
                    'shouybd': '手眼标定', 'souyanbiaoding': '手眼标定',
                    'dyymx': '大语言模型', 'jszn': '具身智能',
                    'lerobot': 'LeRobot', 'smolvla': 'SmolVLA', 'xense': 'Xense',
                    'taccap': 'TacCap', 'rostwo': 'ROS2', 'gpu': 'GPU',
                    'api': 'API', 'llm': 'LLM', 'ai': 'AI', 'lerob': 'LeRobot',
                    'pytroch': 'PyTorch', 'githb': 'GitHub', 'develo': 'development',
                }
                for code, expected in cases.items():
                    with self.subTest(code=code):
                        choose(code, expected)

                learned = {'gpu': 'GPU', 'ai': 'AI', 'sys': '四元数',
                           'lerob': 'LeRobot', 'pytroch': 'PyTorch', 'llm': 'LLM'}
                for code, expected in learned.items():
                    candidates = page(code)
                    self.assertEqual(candidates[0], expected)
                    self.assertEqual(candidates.count(expected), 1)
                self.assertEqual(page('women')[0], '我们')

                lib.RimeSetOption(session, b'incognito_mode', 1)
                self.assertEqual(page('ai')[0], '爱')
                choose('ai', '爱')
                lib.RimeSetOption(session, b'incognito_mode', 0)

                # A different input context must see the same choice. Selecting
                # ordinary pinyin clears only the preference for this exact code.
                lib.RimeDestroySession(session)
                session = lib.RimeCreateSession()
                self.assertTrue(lib.RimeSelectSchema(session, b'rime_ice'))
                self.assertEqual(page('ai')[0], 'AI')
                choose('ai', '爱')
                self.assertEqual(page('ai')[0], '爱')
                self.assertEqual(page('gpu')[0], 'GPU')
                choose('women', 'women', by_number=True)
                self.assertEqual(page('women')[0], 'women')
                choose('women', '我们', by_number=True)
                self.assertEqual(page('women')[0], '我们')
            finally:
                lib.RimeDestroySession(session)
                lib.RimeFinalize()


if __name__ == '__main__':
    unittest.main()

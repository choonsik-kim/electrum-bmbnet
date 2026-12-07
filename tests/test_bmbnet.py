"""bmbnet-specific tests (electrum-bmbnet fork)."""
from electrum import constants
from electrum import blockchain
from electrum.blockchain import Blockchain, InvalidHeader, hash_header
from electrum import wallet_db

from . import ElectrumTestCase

EASY_BITS = 0x207fffff  # target ~ 2**255: ~50% of nonces satisfy PoW
HARD_BITS = 0x1d00ffff  # bitcoin genesis difficulty: practically impossible for a random nonce


def _make_header(height: int, bits: int, *, want_valid_pow: bool) -> dict:
    target = Blockchain.bits_to_target(bits)
    h = {
        'version': 0x20000000,
        'prev_block_hash': '11' * 32,
        'merkle_root': '22' * 32,
        'timestamp': 1_700_000_000,
        'bits': bits,
        'nonce': 0,
        'block_height': height,
    }
    for nonce in range(10_000):
        h['nonce'] = nonce
        ok = int(hash_header(h), 16) <= target
        if ok == want_valid_pow:
            return h
    raise RuntimeError("could not build header")


class TestBMBnetConstants(ElectrumTestCase):

    def test_bmbnet_registered(self):
        names = [net.NET_NAME for net in constants.NETS_LIST]
        self.assertIn('bmbnet', names)
        net = constants.BMBnet
        self.assertEqual('bmbnet', net.cli_flag())
        self.assertEqual('bmbnet', net.datadir_subdir())
        self.assertEqual('000000002f614682b2b4014d4948eeccf606221496572b2e7e6864404c36a163', net.GENESIS)
        self.assertEqual({'t': '40008', 's': '40009'}, net.DEFAULT_PORTS)
        self.assertFalse(net.TESTNET)

    def test_bmbnet_servers_and_checkpoints_load(self):
        net = constants.BMBnet
        self.assertIn('wallet.mobick.info', net.DEFAULT_SERVERS)
        self.assertEqual([], net.CHECKPOINTS)

    def test_wallet_db_seed_version_supports_v73(self):
        # 4.8.4 writes 74 and must be able to open (and upgrade) files at version 73
        self.assertGreaterEqual(wallet_db.FINAL_SEED_VERSION, 73)
        self.assertEqual(74, wallet_db.FINAL_SEED_VERSION)


class TestBMBnetHeaderRule(ElectrumTestCase):
    """52500 hard-fork rule: <=52500 normal bits check; >52500 accept server bits, still check PoW."""

    def setUp(self):
        super().setUp()
        constants.BMBnet.set_as_network()

    def tearDown(self):
        constants.BitcoinMainnet.set_as_network()
        super().tearDown()

    def _verify(self, header, expected_target):
        Blockchain.verify_header(header, header['prev_block_hash'], expected_target)

    def test_above_52500_accepts_server_bits_with_valid_pow(self):
        h = _make_header(52501, EASY_BITS, want_valid_pow=True)
        # expected target (from local retarget calc) differs from server bits -> still accepted
        self._verify(h, Blockchain.bits_to_target(HARD_BITS))

    def test_above_52500_rejects_insufficient_pow(self):
        h = _make_header(52501, EASY_BITS, want_valid_pow=False)
        with self.assertRaises(InvalidHeader) as ctx:
            self._verify(h, Blockchain.bits_to_target(EASY_BITS))
        self.assertIn('insufficient proof of work', str(ctx.exception))

    def test_at_52500_bits_mismatch_rejected(self):
        h = _make_header(52500, EASY_BITS, want_valid_pow=True)
        with self.assertRaises(InvalidHeader) as ctx:
            self._verify(h, Blockchain.bits_to_target(HARD_BITS))
        self.assertIn('bits mismatch', str(ctx.exception))

    def test_at_52500_matching_bits_accepted(self):
        h = _make_header(52500, EASY_BITS, want_valid_pow=True)
        self._verify(h, Blockchain.bits_to_target(EASY_BITS))

    def test_mainnet_unaffected_above_52500(self):
        constants.BitcoinMainnet.set_as_network()
        h = _make_header(52501, EASY_BITS, want_valid_pow=True)
        with self.assertRaises(InvalidHeader) as ctx:
            self._verify(h, Blockchain.bits_to_target(HARD_BITS))
        self.assertIn('bits mismatch', str(ctx.exception))

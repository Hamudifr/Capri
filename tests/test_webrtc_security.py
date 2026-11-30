"""Tests for S156 WebRTC / real-time media security."""

import unittest

from capri_runtime.webrtc_security import (
    DataChannelConfig,
    MediaConfig,
    SDPOffer,
    SignalingChannel,
    WebRTCSecurityError,
    check_data_channel,
    check_media,
    check_signaling,
    score_webrtc_risk,
    validate_sdp_offer,
)


class TestPeerConnection(unittest.TestCase):
    def test_create(self):
        from capri_runtime.webrtc_security import PeerConnection
        p = PeerConnection("pc1", role="offerer", state="new")
        self.assertEqual(p.connection_id, "pc1")

    def test_invalid_role(self):
        from capri_runtime.webrtc_security import PeerConnection
        with self.assertRaises(WebRTCSecurityError):
            PeerConnection("pc1", role="relay")

    def test_invalid_state(self):
        from capri_runtime.webrtc_security import PeerConnection
        with self.assertRaises(WebRTCSecurityError):
            PeerConnection("pc1", state="paused")


class TestSignaling(unittest.TestCase):
    def test_safe(self):
        c = SignalingChannel("sig1", encrypted=True, authenticated=True,
                             origin_checked=True)
        v = check_signaling(c)
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_signaling(SignalingChannel("sig1", authenticated=True,
                                             origin_checked=True))
        self.assertIn("signaling-not-encrypted", v.reasons)

    def test_origin_unchecked(self):
        v = check_signaling(SignalingChannel("sig1", encrypted=True,
                                             authenticated=True))
        self.assertIn("signaling-origin-unchecked", v.reasons)


class TestMedia(unittest.TestCase):
    def test_safe(self):
        v = check_media(MediaConfig(dtls_enabled=True, srtcp_enabled=True))
        self.assertTrue(v.safe)

    def test_dtls_off(self):
        v = check_media(MediaConfig(srtcp_enabled=True))
        self.assertIn("dtls-not-enabled", v.reasons)

    def test_srtcp_off(self):
        v = check_media(MediaConfig(dtls_enabled=True))
        self.assertIn("srtcp-not-enabled", v.reasons)

    def test_mixed_ciphers(self):
        v = check_media(MediaConfig(dtls_enabled=True, srtcp_enabled=True,
                                    mixed_ciphers=True))
        self.assertIn("mixed-cipher-suites", v.reasons)


class TestDataChannel(unittest.TestCase):
    def test_safe(self):
        v = check_data_channel(DataChannelConfig(encrypted=True,
                                                 origin_restricted=True,
                                                 negotiated=True))
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_data_channel(DataChannelConfig(origin_restricted=True,
                                                 negotiated=True))
        self.assertIn("data-channel-not-encrypted", v.reasons)

    def test_not_negotiated(self):
        v = check_data_channel(DataChannelConfig(encrypted=True,
                                                 origin_restricted=True))
        self.assertIn("data-channel-not-negotiated", v.reasons)


class TestSDP(unittest.TestCase):
    def test_valid(self):
        o = SDPOffer("o1", ice_candidates=3,
                     dtls_fingerprint="aa:bb:cc")
        v = validate_sdp_offer(o)
        self.assertTrue(v.valid)

    def test_missing_fingerprint(self):
        v = validate_sdp_offer(SDPOffer("o1"))
        self.assertIn("missing-dtls-fingerprint", v.reasons)

    def test_invalid(self):
        o = SDPOffer("o1", dtls_fingerprint="aa:bb", valid=False)
        v = validate_sdp_offer(o)
        self.assertIn("offer-invalid", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        from capri_runtime.webrtc_security import PeerConnection
        p = PeerConnection("pc1")
        sig = check_signaling(SignalingChannel("sig1", encrypted=True,
                                               authenticated=True,
                                               origin_checked=True))
        media = check_media(MediaConfig(dtls_enabled=True,
                                        srtcp_enabled=True))
        data = check_data_channel(DataChannelConfig(encrypted=True,
                                                    origin_restricted=True,
                                                    negotiated=True))
        offer = validate_sdp_offer(SDPOffer("o1", dtls_fingerprint="aa:bb"))
        r = score_webrtc_risk(p, sig, media, data, offer)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_bad_signaling(self):
        from capri_runtime.webrtc_security import PeerConnection
        p = PeerConnection("pc1")
        sig = check_signaling(SignalingChannel("sig1"))
        media = check_media(MediaConfig(dtls_enabled=True,
                                        srtcp_enabled=True))
        data = check_data_channel(DataChannelConfig(encrypted=True,
                                                    origin_restricted=True,
                                                    negotiated=True))
        offer = validate_sdp_offer(SDPOffer("o1", dtls_fingerprint="aa:bb"))
        r = score_webrtc_risk(p, sig, media, data, offer)
        self.assertIn("signaling-not-encrypted", r.factors)

    def test_bad_media_and_data(self):
        from capri_runtime.webrtc_security import PeerConnection
        p = PeerConnection("pc1")
        sig = check_signaling(SignalingChannel("sig1", encrypted=True,
                                               authenticated=True,
                                               origin_checked=True))
        media = check_media(MediaConfig())
        data = check_data_channel(DataChannelConfig())
        offer = validate_sdp_offer(SDPOffer("o1", dtls_fingerprint="aa:bb"))
        r = score_webrtc_risk(p, sig, media, data, offer)
        self.assertIn("dtls-not-enabled", r.factors)
        self.assertIn("data-channel-not-encrypted", r.factors)

    def test_critical(self):
        from capri_runtime.webrtc_security import PeerConnection
        p = PeerConnection("pc1")
        sig = check_signaling(SignalingChannel("sig1"))
        media = check_media(MediaConfig())
        data = check_data_channel(DataChannelConfig())
        offer = validate_sdp_offer(SDPOffer("o1"))
        r = score_webrtc_risk(p, sig, media, data, offer)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()

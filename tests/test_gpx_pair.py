from pathlib import Path
import tempfile, unittest
from gpx_pair import clean, speeds, pair, iso


class TrackTests(unittest.TestCase):
    def test_noise_gaps_and_duplicates(self):
        rows=[(0,1),(1,1.0001),(2,60),(3,1.0003),(3,1.0003),(4,91),
              (28,1.0005),(29,1.0006),(30,1.0007),(31,60)]
        xml='<gpx><trk><trkseg>'+''.join(f'<trkpt lat="{x}" lon="5"><time>{iso(t)}</time></trkpt>' for t,x in rows)+'</trkseg></trk></gpx>'
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/'test.gpx';src.write_text(xml); tracks,counts=clean(src)
        self.assertEqual([len(t) for t in tracks],[3,3]); self.assertEqual(counts['spike'],1)
        self.assertEqual(counts['invalid'],1); self.assertEqual(counts['nonmonotonic'],1)
        self.assertTrue(all(38<s<42 for k,t,s in speeds(tracks)))

    def test_gps_in_recording_pause_is_not_used(self):
        anchors=[[0,60,iso(3600),iso(3660)],[62,122,iso(5400),iso(5460)]]
        samples=[(1,3615,50),(2,3900,0),(3,5445,30)]
        self.assertEqual(list(pair(samples,anchors,123)),[(15,1,50),(107,3,30)])
        with self.assertRaises(ValueError): list(pair(samples,[[0,120,iso(3600),iso(5460)]],123))

if __name__=='__main__': unittest.main()

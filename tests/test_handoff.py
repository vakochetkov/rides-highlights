import unittest
from pathlib import Path
import xml.etree.ElementTree as ET
from premiere import cuts,xml
from usage_report import elapsed


class Handoff(unittest.TestCase):
    def test_overlapping_jobs_do_not_double_wall_time(self):
        jobs=[dict(start=t,wall_s=w) for t,w in [(20,5),(0,9),(6,5),(2,3)]]
        self.assertEqual(elapsed(jobs),16)

    def test_editable_cuts_preserve_source_position_and_links(self):
        p=Path('ride & day.mp4').resolve()
        root=ET.fromstring(xml(p,120,[(5,12,'A & B'),(60,70,'Next')],'Day'))
        v=root.findall('.//sequence/media/video/track/clipitem');a=root.findall('.//sequence/media/audio/track/clipitem')
        self.assertEqual((len(v),len(a)),(2,2));self.assertEqual(root.findtext('sequence/duration'),'510')
        self.assertEqual(v[0].findtext('file/pathurl'),p.as_uri())
        self.assertEqual(v[0].findtext('file/media/audio/samplecharacteristics/samplerate'),'32000')
        for lane in (v,a):
            self.assertEqual(lane[1].findtext('start'),'210');self.assertEqual(lane[1].findtext('in'),'1800')
            self.assertEqual(lane[1].findtext('out'),'2100')
            self.assertEqual([x.text for x in lane[1].findall('link/linkclipref')],['video-2','audio-2'])

    def test_no_invalid_clip_or_edited_outside_recording(self):
        for rows in [[],[(0,15,'long')],[(0,1,'first'),(.5,2,'overlap')],[(1,1.002,'zero frames')]]:
            with self.assertRaises(ValueError):cuts(rows,10)

if __name__=='__main__':unittest.main()

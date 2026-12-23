import unittest

import pets
import props


class PetTest(unittest.TestCase):
    def test_every_animal_draws(self):
        for name in list(pets.PETS)[1:]:
            for stage in range(4):
                for eye in ("open", "closed", "happy", "tired"):
                    im = pets.draw(name, eye=eye, stage=stage)
                    self.assertEqual(im.size, (pets.W, pets.H))
                    self.assertIsNotNone(im.getbbox())

    def test_tricks_start_and_end_on_the_ground(self):
        for name in list(pets.PETS)[1:]:
            for t in (0, props.TRICK_SEC[name] - .001):
                dx, up, _, _ = props.pose(name, t, 1.5, 170, 90)
                self.assertAlmostEqual(dx, 0, delta=.5)
                self.assertAlmostEqual(up, 0, delta=.5)


if __name__ == "__main__":
    unittest.main()

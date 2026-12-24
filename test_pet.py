import unittest

import pets
import props
import run
import sprite
import walk


class PetTest(unittest.TestCase):
    def test_every_animal_draws(self):
        for name in list(pets.PETS)[1:]:
            for stage in range(4):
                for eye in ("open", "closed", "happy", "tired"):
                    im = pets.draw(name, eye=eye, stage=stage)
                    if pets.is_traced(name):          # 따온 그림은 동물과 단계마다 칸 수가 다르다
                        self.assertEqual(im.width * 36 % im.height, 0)
                        continue
                    self.assertEqual(im.size, (pets.W, pets.H))
                    self.assertIsNotNone(im.getbbox())

    def test_walking_and_looking(self):
        for name in list(pets.PETS)[1:]:
            for stage in range(4):
                for pose in ("look",) + (("walk",) if name in walk.SIDE else ()):
                    for t in range(10 if pose == "walk" and name != "rabbit" else 4):
                        self.assertGreaterEqual(pets.draw(name, t=t, stage=stage, pose=pose).getbbox()[3], 32)
                self.assertIsNotNone(sprite.draw(stage=stage, front=True).getbbox())

    def test_running_up(self):
        for name in run.RUNNERS:
            if pets.is_traced(name):
                continue
            for color in pets.COLORS[name]:
                for stage in range(4):
                    for t in range(run.FRAMES):
                        im = pets.draw(name, t=t, stage=stage, pose="run", color=color)
                        self.assertEqual(im.size, (run.GW, run.GH))
                        self.assertEqual(im.getbbox()[3], run.GH)
        for name in ("bee",):
            for t in range(run.FRAMES):
                self.assertGreaterEqual(pets.draw(name, t=t, pose="run").getbbox()[3], 32)
        self.assertAlmostEqual(run.zoom(0), 1)
        self.assertAlmostEqual(run.zoom(run.COME_SEC), 1)

    def test_tricks_start_and_end_on_the_ground(self):
        for name in list(pets.PETS)[1:]:
            for t in (0, props.TRICK_SEC[name] - .001):
                dx, up, _, _ = props.pose(name, t, 1.5, 170, 90)
                self.assertAlmostEqual(dx, 0, delta=.5)
                self.assertAlmostEqual(up, 0, delta=.5)


if __name__ == "__main__":
    unittest.main()

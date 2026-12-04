import unittest

from dice import parse, parse_keep, roll


class FixedRng:
    def __init__(self, values):
        self.values = list(values)

    def randint(self, low, high):
        value = self.values.pop(0)
        assert low <= value <= high
        return value


class DiceTests(unittest.TestCase):
    def test_parse_defaults(self):
        self.assertEqual(parse("d6"), (1, 6, 0))
        self.assertEqual(parse("2D20+3"), (2, 20, 3))
        self.assertEqual(parse("1d8-1"), (1, 8, -1))

    def test_parse_rejects_invalid(self):
        for expression in ("d", "2x6", "0d6", "2d1", "101d6"):
            with self.assertRaises(ValueError):
                parse(expression)

    def test_roll_with_fixed_rng(self):
        result = roll("2d6+3", FixedRng([2, 5]))
        self.assertEqual(result["rolls"], [2, 5])
        self.assertEqual(result["total"], 10)

    def test_roll_respects_sides(self):
        result = roll("3d4", FixedRng([1, 4, 3]))
        self.assertEqual(result["total"], 8)


class MinMaxTests(unittest.TestCase):
    def test_single_die(self):
        from dice import min_max

        self.assertEqual(min_max("d6"), {"min": 1, "max": 6})

    def test_multiple_dice_with_modifier(self):
        from dice import min_max

        self.assertEqual(min_max("2d20+3"), {"min": 5, "max": 43})

    def test_negative_modifier(self):
        from dice import min_max

        self.assertEqual(min_max("1d8-1"), {"min": 0, "max": 7})


class KeepDropTests(unittest.TestCase):
    def test_parse_keep(self):
        self.assertEqual(parse_keep("4d6kh3"), (4, 6, 0, "kh", 3))
        self.assertEqual(parse_keep("4d6kl1+2"), (4, 6, 2, "kl", 1))

    def test_parse_keep_returns_none_for_normal_expressions(self):
        self.assertIsNone(parse_keep("2d6+3"))

    def test_parse_keep_rejects_out_of_range(self):
        for expression in ("4d6kh0", "4d6kh5", "4d6kl0", "101d6kh1"):
            with self.assertRaises(ValueError):
                parse_keep(expression)

    def test_roll_keeps_highest_dice(self):
        result = roll("4d6kh3", FixedRng([2, 6, 3, 5]))
        self.assertEqual(result["rolls"], [2, 6, 3, 5])
        self.assertEqual(result["kept"], [6, 5, 3])
        self.assertEqual(result["total"], 14)

    def test_roll_keeps_lowest_die(self):
        result = roll("4d6kl1+2", FixedRng([2, 6, 3, 5]))
        self.assertEqual(result["kept"], [2])
        self.assertEqual(result["total"], 4)

    def test_normal_roll_has_no_kept_key(self):
        result = roll("2d6+3", FixedRng([2, 5]))
        self.assertNotIn("kept", result)


class AdvantageTests(unittest.TestCase):
    def test_roll_advantage_keeps_highest(self):
        from dice import roll_advantage

        result = roll_advantage(20, FixedRng([5, 17]))
        self.assertEqual(result["rolls"], [5, 17])
        self.assertEqual(result["kept"], 17)
        self.assertEqual(result["total"], 17)

    def test_roll_disadvantage_keeps_lowest(self):
        from dice import roll_disadvantage

        result = roll_disadvantage(20, FixedRng([5, 17]))
        self.assertEqual(result["rolls"], [5, 17])
        self.assertEqual(result["kept"], 5)
        self.assertEqual(result["total"], 5)

    def test_advantage_validates_sides(self):
        from dice import roll_advantage, roll_disadvantage

        for sides in (1, 1001):
            with self.assertRaises(ValueError):
                roll_advantage(sides)
            with self.assertRaises(ValueError):
                roll_disadvantage(sides)


class SumRollsTests(unittest.TestCase):
    def test_multiple_expressions(self):
        from dice import sum_rolls

        result = sum_rolls(["1d6", "2d6+3"], FixedRng([4, 2, 5]))
        self.assertEqual(result["totals"], [4, 10])
        self.assertEqual(result["total"], 14)

    def test_total_equals_sum_of_totals(self):
        from dice import sum_rolls

        result = sum_rolls(["1d6", "1d6", "1d6"], FixedRng([1, 2, 6]))
        self.assertEqual(result["total"], sum(result["totals"]))

    def test_empty_raises(self):
        from dice import sum_rolls

        with self.assertRaises(ValueError):
            sum_rolls([])


class RollManyTests(unittest.TestCase):
    def test_roll_many_statistics(self):
        from dice import roll_many

        result = roll_many("1d6", 3, FixedRng([2, 6, 4]))
        self.assertEqual(result["totals"], [2, 6, 4])
        self.assertEqual(result["minimum"], 2)
        self.assertEqual(result["maximum"], 6)
        self.assertEqual(result["average"], 4.0)

    def test_roll_many_validates_times(self):
        from dice import roll_many

        with self.assertRaises(ValueError):
            roll_many("1d6", 0)


class ExpectedValueTests(unittest.TestCase):
    def test_mean_for_single_die(self):
        from dice import expected_value

        self.assertEqual(expected_value("1d20"), 10.5)

    def test_mean_includes_modifier(self):
        from dice import expected_value

        self.assertEqual(expected_value("2d6+3"), 10.0)

    def test_rejects_invalid_expression(self):
        from dice import expected_value

        with self.assertRaises(ValueError):
            expected_value("nope")


class AbilityCheckTests(unittest.TestCase):
    def test_success(self):
        from dice import ability_check

        result = ability_check(3, 15, FixedRng([15]))
        self.assertEqual(
            result,
            {
                "roll": 15,
                "modifier": 3,
                "total": 18,
                "dc": 15,
                "success": True,
            },
        )

    def test_failure(self):
        from dice import ability_check

        result = ability_check(0, 10, FixedRng([5]))
        self.assertEqual(result["roll"], 5)
        self.assertEqual(result["total"], 5)
        self.assertFalse(result["success"])

    def test_negative_modifier(self):
        from dice import ability_check

        result = ability_check(-2, 9, FixedRng([10]))
        self.assertEqual(result["total"], 8)
        self.assertFalse(result["success"])

    def test_rejects_non_int_modifier_and_dc(self):
        from dice import ability_check

        with self.assertRaises(ValueError):
            ability_check("2", 10, FixedRng([10]))
        with self.assertRaises(ValueError):
            ability_check(0, 10.5, FixedRng([10]))


if __name__ == "__main__":
    unittest.main()

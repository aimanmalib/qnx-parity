import unittest

from qnxparity import config


class DefaultsTest(unittest.TestCase):
    def test_packaged_defaults_load(self):
        data = config.defaults()
        for name in config.REQUIRED_EXIT_CODES:
            self.assertIsInstance(data["exit"][name], int)
        self.assertIsInstance(data["target"]["path"], list)
        self.assertTrue(data["target"]["path"])

    def test_exit_codes_are_distinct(self):
        codes = [config.exit_code(n) for n in config.REQUIRED_EXIT_CODES]
        self.assertEqual(len(codes), len(set(codes)))

    def test_missing_exit_table_is_named(self):
        with self.assertRaisesRegex(config.ConfigError, r"\[exit\]"):
            config.parse('[target]\npath = ["/bin"]\n')

    def test_duplicate_exit_code_rejected(self):
        text = "[exit]\nok = 0\nunexplained = 1\nstale = 1\nerror = 3\nusage = 64\n"
        with self.assertRaisesRegex(config.ConfigError, "distinct"):
            config.parse(text)

    def test_non_integer_exit_code_rejected(self):
        text = '[exit]\nok = 0\nunexplained = "1"\nstale = 2\nerror = 3\nusage = 64\n'
        with self.assertRaisesRegex(config.ConfigError, "unexplained"):
            config.parse(text)

    def test_broken_toml_is_a_config_error(self):
        with self.assertRaises(config.ConfigError):
            config.parse("[exit\n")


if __name__ == "__main__":
    unittest.main()

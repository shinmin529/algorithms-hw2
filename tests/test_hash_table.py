import unittest

from src.hash_table import HashTable


class HashTableTests(unittest.TestCase):
    def test_initial_capacity_and_missing_key(self):
        table = HashTable()

        self.assertEqual(table.capacity, 8)
        self.assertEqual(table.size, 0)
        with self.assertRaises(KeyError):
            table.get("missing")

    def test_insert_update_and_delete(self):
        table = HashTable()

        table.put("key", "first")
        table.put("key", "updated")

        self.assertEqual(table.get("key"), "updated")
        self.assertEqual(table.size, 1)
        self.assertEqual(table.delete("key"), "updated")
        self.assertEqual(table.size, 0)
        with self.assertRaises(KeyError):
            table.get("key")
        with self.assertRaises(KeyError):
            table.delete("key")

    def test_colliding_keys_remain_independent(self):
        table = HashTable()

        # "a" and "i" have the same Horner hash modulo the initial capacity.
        table.put("a", "first")
        table.put("i", "second")

        self.assertEqual(table.get("a"), "first")
        self.assertEqual(table.get("i"), "second")
        self.assertEqual(table.delete("a"), "first")
        self.assertEqual(table.get("i"), "second")

    def test_resize_happens_only_above_load_factor_threshold(self):
        table = HashTable()

        for index in range(6):
            table.put(f"key-{index}", str(index))
        self.assertEqual(table.capacity, 8)

        table.put("key-6", "6")
        self.assertEqual(table.capacity, 16)

        for index in range(7):
            with self.subTest(index=index):
                self.assertEqual(table.get(f"key-{index}"), str(index))

    def test_multiple_resizes_preserve_entries(self):
        table = HashTable()

        for index in range(13):
            table.put(f"key-{index}", str(index))

        self.assertEqual(table.capacity, 32)
        for index in range(13):
            with self.subTest(index=index):
                self.assertEqual(table.get(f"key-{index}"), str(index))


if __name__ == "__main__":
    unittest.main()

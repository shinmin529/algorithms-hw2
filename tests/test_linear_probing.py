import unittest

from src.hash_table import LinearProbingHashTable


class LinearProbingHashTableTests(unittest.TestCase):
    def test_insert_and_search(self):
        table = LinearProbingHashTable()

        table.put("key", "value")

        self.assertEqual(table.get("key"), "value")
        self.assertEqual(table.size, 1)

    def test_put_updates_existing_key(self):
        table = LinearProbingHashTable()

        table.put("key", "first")
        table.put("key", "updated")

        self.assertEqual(table.get("key"), "updated")
        self.assertEqual(table.size, 1)

    def test_collisions_preserve_distinct_values(self):
        table = LinearProbingHashTable(initial_capacity=8, auto_resize=False)

        # "a" and "i" have the same Horner hash modulo 8.
        table.put("a", "first")
        table.put("i", "second")

        self.assertEqual(table.get("a"), "first")
        self.assertEqual(table.get("i"), "second")
        self.assertEqual(table.size, 2)

    def test_probe_wraps_from_last_slot_to_first(self):
        table = LinearProbingHashTable(initial_capacity=5, auto_resize=False)

        # These keys all hash to slot 4 modulo 5.
        for key in ("c", "h", "m"):
            table.put(key, key.upper())

        self.assertEqual(table._slots[4], ("c", "C"))
        self.assertEqual(table._slots[0], ("h", "H"))
        self.assertEqual(table._slots[1], ("m", "M"))
        self.assertEqual(table.get("m"), "M")

    def test_delete_in_collision_cluster_keeps_later_keys_searchable(self):
        table = LinearProbingHashTable(initial_capacity=8, auto_resize=False)
        for key in ("a", "i", "q"):
            table.put(key, key.upper())

        self.assertEqual(table.delete("i"), "I")
        self.assertEqual(table.get("q"), "Q")
        self.assertEqual(table.size, 2)

    def test_deleted_slot_is_reused_without_duplicate_key(self):
        table = LinearProbingHashTable(initial_capacity=8, auto_resize=False)
        for key in ("a", "i", "q"):
            table.put(key, key.upper())
        deleted_index = (table._index_for("a") + 1) % table.capacity

        table.delete("i")
        table.put("q", "updated")

        self.assertEqual(table.get("q"), "updated")
        self.assertEqual(table.size, 2)
        self.assertIs(table._slots[deleted_index], table._TOMBSTONE)

        table.put("z", "new")
        self.assertNotIn(table._TOMBSTONE, table._slots)
        self.assertEqual(table.size, 3)

    def test_missing_key_get_and_delete_raise_key_error(self):
        table = LinearProbingHashTable()

        with self.assertRaises(KeyError):
            table.get("missing")
        with self.assertRaises(KeyError):
            table.delete("missing")
        self.assertEqual(table.size, 0)

    def test_non_string_keys_raise_type_error(self):
        table = LinearProbingHashTable()

        with self.assertRaises(TypeError):
            table.put(1, "value")
        with self.assertRaises(TypeError):
            table.get(1)
        with self.assertRaises(TypeError):
            table.delete(1)

    def test_resize_above_load_factor_threshold_preserves_entries(self):
        table = LinearProbingHashTable()

        for index in range(6):
            table.put(f"key-{index}", str(index))
        self.assertEqual(table.capacity, 8)

        table.put("key-6", "6")

        self.assertEqual(table.capacity, 16)
        self.assertEqual(table.size, 7)
        for index in range(7):
            with self.subTest(index=index):
                self.assertEqual(table.get(f"key-{index}"), str(index))

    def test_fixed_capacity_table_raises_when_full(self):
        table = LinearProbingHashTable(initial_capacity=3, auto_resize=False)
        for index in range(3):
            table.put(f"key-{index}", str(index))

        with self.assertRaises(OverflowError):
            table.put("another-key", "value")
        with self.assertRaises(KeyError):
            table.get("missing")
        with self.assertRaises(KeyError):
            table.delete("missing")
        self.assertEqual(table.size, 3)

    def test_size_tracks_insertions_updates_and_deletions(self):
        table = LinearProbingHashTable()

        table.put("first", "1")
        table.put("second", "2")
        table.put("first", "updated")
        self.assertEqual(table.size, 2)

        table.delete("first")
        self.assertEqual(table.size, 1)
        table.delete("second")
        self.assertEqual(table.size, 0)


if __name__ == "__main__":
    unittest.main()

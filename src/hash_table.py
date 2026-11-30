class _Node:
    __slots__ = ("key", "value", "next")

    def __init__(self, key, value, next_node=None):
        self.key = key
        self.value = value
        self.next = next_node


class HashTable:
    def __init__(self):
        self._buckets = [None] * 8
        self._size = 0

    @property
    def capacity(self):
        return len(self._buckets)

    @property
    def size(self):
        return self._size

    def _index_for(self, key):
        if not isinstance(key, str):
            raise TypeError("Hash table keys must be strings")

        value = 0
        for character in key:
            value = (31 * value + ord(character)) % self.capacity
        return value

    def put(self, key, value):
        index = self._index_for(key)
        node = self._buckets[index]

        while node is not None:
            if node.key == key:
                node.value = value
                return
            node = node.next

        self._buckets[index] = _Node(key, value, self._buckets[index])
        self._size += 1

        if self._size * 4 > self.capacity * 3:
            self._resize()

    def get(self, key):
        index = self._index_for(key)
        node = self._buckets[index]

        while node is not None:
            if node.key == key:
                return node.value
            node = node.next

        raise KeyError(key)

    def delete(self, key):
        index = self._index_for(key)
        node = self._buckets[index]
        previous = None

        while node is not None:
            if node.key == key:
                if previous is None:
                    self._buckets[index] = node.next
                else:
                    previous.next = node.next
                self._size -= 1
                return node.value
            previous = node
            node = node.next

        raise KeyError(key)

    def _resize(self):
        old_buckets = self._buckets
        self._buckets = [None] * (self.capacity * 2)

        for bucket in old_buckets:
            node = bucket
            while node is not None:
                next_node = node.next
                index = self._index_for(node.key)
                node.next = self._buckets[index]
                self._buckets[index] = node
                node = next_node


class LinearProbingHashTable:
    _TOMBSTONE = object()

    def __init__(self, initial_capacity=8, auto_resize=True):
        if not isinstance(initial_capacity, int) or isinstance(initial_capacity, bool):
            raise TypeError("Initial capacity must be a positive integer")
        if initial_capacity <= 0:
            raise ValueError("Initial capacity must be a positive integer")

        self._slots = [None] * initial_capacity
        self._size = 0
        self._auto_resize = auto_resize

    @property
    def capacity(self):
        return len(self._slots)

    @property
    def size(self):
        return self._size

    def _index_for(self, key):
        if not isinstance(key, str):
            raise TypeError("Hash table keys must be strings")

        value = 0
        for character in key:
            value = (31 * value + ord(character)) % self.capacity
        return value

    def put(self, key, value):
        start = self._index_for(key)

        while True:
            first_tombstone = None

            for offset in range(self.capacity):
                index = (start + offset) % self.capacity
                slot = self._slots[index]

                if slot is None:
                    if (
                        (self._size + 1) * 4 > self.capacity * 3
                        and self._auto_resize
                    ):
                        self._resize()
                        start = self._index_for(key)
                        break

                    target = first_tombstone if first_tombstone is not None else index
                    self._slots[target] = (key, value)
                    self._size += 1
                    return

                if slot is self._TOMBSTONE:
                    if first_tombstone is None:
                        first_tombstone = index
                    continue

                if slot[0] == key:
                    self._slots[index] = (key, value)
                    return
            else:
                if first_tombstone is not None:
                    if (
                        (self._size + 1) * 4 > self.capacity * 3
                        and self._auto_resize
                    ):
                        self._resize()
                        start = self._index_for(key)
                        continue

                    self._slots[first_tombstone] = (key, value)
                    self._size += 1
                    return

                if not self._auto_resize:
                    raise OverflowError("Hash table is full")

                self._resize()
                start = self._index_for(key)
                continue

            continue

    def get(self, key):
        start = self._index_for(key)

        for offset in range(self.capacity):
            index = (start + offset) % self.capacity
            slot = self._slots[index]

            if slot is None:
                break
            if slot is not self._TOMBSTONE and slot[0] == key:
                return slot[1]

        raise KeyError(key)

    def delete(self, key):
        start = self._index_for(key)

        for offset in range(self.capacity):
            index = (start + offset) % self.capacity
            slot = self._slots[index]

            if slot is None:
                break
            if slot is not self._TOMBSTONE and slot[0] == key:
                self._slots[index] = self._TOMBSTONE
                self._size -= 1
                return slot[1]

        raise KeyError(key)

    def _resize(self):
        old_slots = self._slots
        self._slots = [None] * (self.capacity * 2)

        for slot in old_slots:
            if slot is self._TOMBSTONE or slot is None:
                continue

            key, value = slot
            index = self._index_for(key)
            for offset in range(self.capacity):
                target = (index + offset) % self.capacity
                if self._slots[target] is None:
                    self._slots[target] = (key, value)
                    break

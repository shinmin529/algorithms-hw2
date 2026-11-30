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

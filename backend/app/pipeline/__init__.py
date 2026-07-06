"""CaissaMinds async write pipeline.

Provides an asyncio.Queue-based write buffer that decouples live WebSocket
handlers from slow database writes.  A Kafka migration path is documented
in async_writer.py.
"""

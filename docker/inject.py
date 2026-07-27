import json
import sys
import uuid
from pathlib import Path

import yaml
from kafka import KafkaProducer
from kafka.admin import KafkaAdminClient, NewTopic


def load_config(config_path: str) -> dict:
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def create_topic(admin_client: KafkaAdminClient, topic_cfg: dict):
    topic_name = topic_cfg["name"]
    num_partitions = topic_cfg.get("num_partitions", 1)
    replication_factor = topic_cfg.get("replication_factor", 1)

    topic = NewTopic(
        name=topic_name,
        num_partitions=num_partitions,
        replication_factor=replication_factor,
    )
    try:
        admin_client.create_topics([topic])
        print(f"✅ Topic '{topic_name}' created (partitions={num_partitions}, rf={replication_factor})")
    except Exception as exc:
        if "Topic with name" in str(exc) and "already exists" in str(exc):
            print(f"ℹ️  Topic '{topic_name}' already exists — skipping creation.")
        else:
            print(f"⚠️  Could not create topic '{topic_name}': {exc}")


def main():
    # Resolve config path: default to topic-config.yaml inside the config/ subdir
    config_dir =  "/app/config/"
    config_path = config_dir + "topic-config.yaml"

    config = load_config(config_path)

    kafka_cfg = config["kafka"]
    topics_cfg = config["topics"]
    messages_cfg = config["messages"]

    bootstrap_servers = kafka_cfg.get("bootstrap_servers", "kafka:29092")
    fallback_path = messages_cfg.get("fallback_path", str(config_dir + "init-messages.txt"))

    # Build per-topic message file map (topic_name -> file_path)
    # Resolve relative paths against the config_dir; absolute paths are kept as-is
    topic_messages = {}
    for t in topics_cfg:
        tname = t["name"]
        mfile = t.get("messages_file")
        if mfile:
            resolved = Path(mfile) if Path(mfile).is_absolute() else Path(fallback_path).with_name(mfile)
            topic_messages[tname] = str(resolved)
        else:
            topic_messages[tname] = fallback_path

    # --- Create all topics first ---
    admin_client = KafkaAdminClient(
        bootstrap_servers=bootstrap_servers,
        client_id="inject-admin",
    )
    for topic_cfg in topics_cfg:
        create_topic(admin_client, topic_cfg)
    admin_client.close()

    # --- Produce messages ---
    producer = KafkaProducer(
        bootstrap_servers=bootstrap_servers,
        key_serializer=lambda k: k.encode("utf-8") if isinstance(k, str) else k,
        value_serializer=lambda v: v.encode("utf-8"),
    )

    # Produce messages per topic from its dedicated file
    for topic_name, msg_file in topic_messages.items():
        try:
            print(f"\n📂 Reading messages for topic '{topic_name}' from: {msg_file}")
            with open(msg_file, "r") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue

                    # Split only on first two `|` to preserve payload integrity
                    parts = line.split("|", 2)
                    if len(parts) < 2:
                        print(f"ℹ️️ Line {line_num}: Skipping malformed line: {line}")
                        continue

                    key = parts[0]
                    payload_str = parts[1]
                    headers_str = parts[2] if len(parts) > 2 else ""

                    print(f"Line {line_num}: Read key: {key}")
                    print(f"Line {line_num}: Read payload: {payload_str}")
                    print(f"Line {line_num}: Read headers: {headers_str}")

                    if not key:
                        key = uuid.uuid4().bytes
                        print(f"ℹ️️ Line {line_num}: Generating UUID for empty key: {key}")

                    # Validate JSON
                    try:
                        json.loads(payload_str)
                    except json.JSONDecodeError:
                        print(f"⚠️ Line {line_num}: Invalid JSON: {payload_str}")
                        continue

                    # Headers must be List[Tuple[bytes, bytes]] for kafka-python
                    headers = []
                    if headers_str:
                        for h in headers_str.split(","):
                            if ":" in h:
                                k, v = h.split(":", 1)
                                print(f"ℹ️️ Header key: {k}     value: {v}")
                                headers.append((k.strip(), v.strip().encode("utf-8")))
                    print(f"Line {line_num}: Prepared headers: {headers}")

                    producer.send(topic_name, key=key, value=payload_str, headers=headers)
                    print(f"✅ Line {line_num}: Produced to topic '{topic_name}' (key={key})")

            print(f"✅ Finished injecting messages for topic '{topic_name}'.")
        except FileNotFoundError:
            print(f"⚠️ Message file '{msg_file}' not found for topic '{topic_name}' — skipping.")
        except Exception as e:
            print(f"❌ Fatal error processing topic '{topic_name}': {e}")
            sys.exit(1)

    producer.flush()
    print("\n✅ All messages injected successfully.")
    producer.close()


if __name__ == "__main__":
    main()
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import TopicAlreadyExistsError


admin = KafkaAdminClient(bootstrap_servers='47.108.21.181:9092')

topics = [
    NewTopic(name='apply_events', num_partitions=3, replication_factor=1),
    NewTopic(name='txn_events', num_partitions=3, replication_factor=1),
]

for topic in topics:
    try:
        admin.create_topics(new_topics=[topic], validate_only=False)
        print('Created topic {}'.format(topic))
    except TopicAlreadyExistsError:
        print('Topic "{}" already exists'.format(topic))
    except Exception as e:
        print('Failed to create topic {}'.format(topic))

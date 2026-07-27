package com.baringhaus.kafkatestconsumer;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Service;

@Service
public class OrderConsumer {

	private static final Logger log = LoggerFactory.getLogger(OrderConsumer.class);


	// Consumes messages from the main orders topic
	@KafkaListener(topics = KafkaConfig.MAIN_TOPIC, groupId = "orders-group")
	public void consumeOrder(String message) {
		log.info("Received order payload: {}", message);

		// Simulated validation failure to trigger our retry/DLT error handler
		if (message.contains("REJECT")) {
			log.warn("Invalid message detected. Triggering exception.");
			throw new IllegalArgumentException("Order was explicitly rejected.");
		}

		log.info("Successfully processed order.");
	}

	// Optional: Listens to the DLT to monitor or alert on failed processing attempts
	@KafkaListener(topics = KafkaConfig.DLT_TOPIC, groupId = "dlt-group")
	public void consumeDeadLetter(String message) {
		log.error("CRITICAL: Message received in DLT: {}", message);
	}
}
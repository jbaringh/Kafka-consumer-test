package com.baringhaus.kafkatestconsumer;


import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.annotation.EnableKafka;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.kafka.listener.DeadLetterPublishingRecoverer;
import org.springframework.kafka.listener.DefaultErrorHandler;
import org.springframework.util.backoff.FixedBackOff;

@Configuration
@EnableKafka
public class KafkaConfig {

  public static final String MAIN_TOPIC = "this.is_a_topic.uat";
  public static final String DLT_TOPIC = "this.is_a_topic.uat.dlt";

  // Configures retry mechanisms and a Dead Letter Queue (DLQ)
  @Bean
  public DefaultErrorHandler errorHandler(KafkaTemplate<Object, Object> template) {
    // Sends failed messages to the DLT after retries are exhausted
    var recoverer = new DeadLetterPublishingRecoverer(template);

    // Retries processing 2 times, waiting 1 second (1000ms) between attempts
    var backOff = new FixedBackOff(1000L, 2L);

    return new DefaultErrorHandler(recoverer, backOff);
  }
}

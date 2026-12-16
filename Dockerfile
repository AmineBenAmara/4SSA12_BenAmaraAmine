FROM eclipse-temurin:21-jre-alpine
RUN addgroup -S spring && adduser -S -G spring spring
WORKDIR /app
COPY --chown=spring:spring backend/target/backend-1.0.0.jar app.jar
USER spring
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=5s --start-period=90s --retries=12 \
  CMD wget -q -O /dev/null http://127.0.0.1:8080/entreprise/all || exit 1
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=70.0", "-jar", "/app/app.jar"]

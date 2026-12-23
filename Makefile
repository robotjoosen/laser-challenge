.PHONY: test

HA_VERSION ?= stable
T ?= tests
TEST_COMPOSE = HA_VERSION=$(HA_VERSION) docker compose -f tests/compose.yaml -p laser-test-$(subst .,-,$(HA_VERSION))

test:
	@$(TEST_COMPOSE) run --rm --build tests $(T); status=$$?; $(TEST_COMPOSE) down -v; exit $$status

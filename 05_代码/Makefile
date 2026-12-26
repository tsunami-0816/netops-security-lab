# netops-security-lab 统一入口（薄封装 · T01 / D-43）
# 说明：本机可能没有 make；py -3.11 make.py <target> 是首选入口，与下面目标同语义。
# 用法：make <target>  |  py -3.11 make.py <target>

PY ?= py -3.11

TARGETS := deps deps-check net-up net-down net-reset net-status check capture math \
           hosts-up hosts-down scan baseline recheck materials docs health test index up down

.PHONY: $(TARGETS) help

help:
	@$(PY) make.py --list

$(TARGETS):
	@$(PY) make.py $@
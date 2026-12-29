# Host tests (Linux or macOS): make -C tests ../build-host/host_pack
OUT ?= $(CURDIR)/../build-host
FIX ?=
APP_VERSION := $(shell sed -n 's/^APP_VERSION[[:space:]]*:=[[:space:]]*//p' ../Makefile)

Z := ../source/third_party/zstd/lib
# -ffp-contract=off: no fused multiply-add, so float results match numpy (as in the NRO build)
FT := ../source/third_party/freetype
FTB := ../source/third_party/ftbuild
FTFLAGS := -I$(FT)/include -I$(FTB) '-DFT_CONFIG_OPTIONS_H="ftoption_2on1.h"' '-DFT_CONFIG_MODULES_H="ftmodule_2on1.h"'
HOSTCC ?= cc
SAN ?=
CC := $(HOSTCC) -Wno-format-truncation -Wno-array-parameter -std=gnu11 -O2 $(SAN) -Wall -Wno-unused-function -ffp-contract=off -fno-strict-aliasing -DZSTD_DISABLE_ASM -I$(Z) -I$(Z)/common $(FTFLAGS)
CORE := ../source/core/*.c ../source/third_party/astc/astc.c $(Z)/common/*.c $(Z)/decompress/*.c
DEPS := ../source/core/*.c ../source/core/*.h

$(OUT)/libft.a: $(FTB)/*.c $(FTB)/*.h
	@mkdir -p $(OUT)/ft
	cd $(OUT)/ft && for f in $(abspath $(FTB))/ft_*.c; do $(HOSTCC) -O2 -w $(subst -I$(FT),-I$(abspath $(FT)),$(subst -I$(FTB),-I$(abspath $(FTB)),$(FTFLAGS))) -c $$f || exit 1; done
	rm -f $@ && ar rcs $@ $(OUT)/ft/*.o

$(OUT)/host_%: host_%.c $(DEPS) $(OUT)/libft.a
	@mkdir -p $(OUT)
	$(CC) -o $@ $< $(CORE) $(OUT)/libft.a -lz -lm

../build-host/%: $(OUT)/% ;
.SECONDARY:

test: $(OUT)/host_pipeline
	$(OUT)/host_pipeline $(FIX)

UI_CORE := ../source/core/library.c ../source/core/theme.c ../source/core/sarc.c ../source/core/tex.c ../source/core/buf.c
$(OUT)/host_ui: host_ui.c $(UI_CORE) ../source/ui.c ../source/ui.h ../source/screens.c ../source/screens.h ../source/i18n.c ../source/i18n.h
	@mkdir -p $(OUT)
	$(HOSTCC) -O2 -Wall '-DAPP_VERSION="$(APP_VERSION)"' -o $@ host_ui.c ../source/ui.c ../source/screens.c ../source/i18n.c $(UI_CORE) -lz -lm

# a stand-in for libusb with this app's MTP responder behind it (tests/test_mtp.sh)
$(OUT)/libusb-1.0.so.0: fake_libusb.c $(DEPS)
	@mkdir -p $(OUT)
	$(CC) -shared -fPIC -Wl,-soname,libusb-1.0.so.0 -o $@ $< ../source/core/mtp.c ../source/core/library.c ../source/core/theme.c ../source/core/sarc.c ../source/core/tex.c ../source/core/buf.c -lz -lm -lpthread

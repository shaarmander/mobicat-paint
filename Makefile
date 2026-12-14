PAINT ?= oil
CXX ?= g++
CXXFLAGS ?= -O3 -std=c++17 -Wall -Wextra
SIZE ?= 1440
SCORE = $(if $(filter watercolor,$(PAINT)),Paper,Drowsy)
OUT = $(if $(filter watercolor,$(PAINT)),Paper,$(if $(filter oil,$(PAINT)),Warmth,$(PAINT)))
.PHONY: still movie swatches test demo studio gallery
atelier: atelier.cpp fibers.h materials.h solve.h
	$(CXX) $(CXXFLAGS) $< -o $@
still: atelier
	./atelier $(SIZE) $(OUT).ppm still $(PAINT) < $(SCORE).paint
	convert $(OUT).ppm $(OUT).png
movie: atelier
	bash render.sh $(SIZE) $(PAINT)
swatches: atelier
	./atelier 1200 samples.ppm still $(PAINT) < Swatches.paint
	convert samples.ppm Brush-Tests.png
test: atelier
	bash tests.sh
demo: atelier
	bash film.sh
gallery: atelier
	$(MAKE) still PAINT=oil SIZE=1440
	$(MAKE) still PAINT=acrylic SIZE=1220
	$(MAKE) still PAINT=gouache SIZE=1220
	$(MAKE) still PAINT=watercolor SIZE=1220
	bash plate.sh
studio: atelier
	python3 desk.py 8219 --open

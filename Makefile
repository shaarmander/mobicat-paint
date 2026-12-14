PAINT ?= oil
CXX ?= g++
CXXFLAGS ?= -O3 -std=c++17 -Wall -Wextra
SIZE ?= 1440
SCORE = $(if $(filter watercolor,$(PAINT)),Paper,Drowsy)
OUT = $(if $(filter watercolor,$(PAINT)),Paper,$(if $(filter oil,$(PAINT)),Warmth,$(PAINT)))
.PHONY: still movie swatches test demo studio gallery
mobicat-paint: mobicat-paint.cpp fibers.h materials.h surface.h contact.h solve.h gesture.h motor.h rack.h toolkit.h pads.h reel.h
	$(CXX) $(CXXFLAGS) $< -o $@
still: mobicat-paint
	./mobicat-paint $(SIZE) $(OUT).ppm still $(PAINT) < $(SCORE).paint
	convert $(OUT).ppm $(OUT).png
movie: mobicat-paint
	bash render.sh $(SIZE) $(PAINT)
swatches: mobicat-paint
	./mobicat-paint 1200 samples.ppm still $(PAINT) < Swatches.paint
	convert samples.ppm Brush-Tests.png
test: mobicat-paint
	bash tests.sh
	python3 test-gestures.py
	python3 test-memory.py
	python3 test-toolkit.py
demo: mobicat-paint
	bash film.sh
gallery: mobicat-paint
	$(MAKE) still PAINT=oil SIZE=1440
	$(MAKE) still PAINT=acrylic SIZE=1220
	$(MAKE) still PAINT=gouache SIZE=1220
	$(MAKE) still PAINT=watercolor SIZE=1220
	bash plate.sh
studio: mobicat-paint
	python3 desk.py 8219 --open

.PHONY: test-artist artist-server
test-artist: mobicat-paint
	python3 test-artist.py
artist-server: mobicat-paint
	@python3 artist_server.py

view3d: view3d.cpp surface.h
	$(CXX) $(CXXFLAGS) -fopenmp $< -o $@

.PHONY: test-spatial
test-spatial: mobicat-paint view3d
	python3 test-spatial.py
	python3 test-surface.py

.PHONY: canvas test-canvas
canvas: canvas-paint canvas-view
canvas-paint: mobicat-paint.cpp $(wildcard *.h)
	$(CXX) $(CXXFLAGS) -DCANVAS_3B $< -o $@
canvas-view: view3d.cpp surface.h cloth.h linen.h liquid-light.h reconstruction.h
	$(CXX) $(CXXFLAGS) -DCANVAS_3B -fopenmp $< -o $@
test-canvas: canvas
	python3 test-canvas.py

.PHONY: test-material
test-material: canvas
	@set -eu; bin=$$(mktemp ./material.XXXXXX); trap 'rm -f "$$bin"' EXIT; \
	$(CXX) $(CXXFLAGS) -DCANVAS_3B test-material.cpp -o "$$bin"; "$$bin"
	python3 test-material.py

.PHONY: test-oil test-convergence
test-oil: canvas
	@set -eu; bin=$$(mktemp ./oil.XXXXXX); trap 'rm -f "$$bin"' EXIT; \
	$(CXX) $(CXXFLAGS) -DCANVAS_3B test-oil.cpp -o "$$bin"; "$$bin" $(PROBE)
	python3 test-oil.py
test-convergence: canvas
	@set -eu; out=$$(mktemp); trap 'rm -f "$$out"' EXIT; python3 oil-study.py "$$out"

.PHONY: test-free-surface
test-free-surface: canvas
	python3 test-free-surface.py

.PHONY: practice test-practice
practice: practice-paint canvas-view
practice-paint: mobicat-paint.cpp $(wildcard *.h) practice/build.py practice/station.h atelier/session.h practice/portrait.patch
	python3 practice/build.py
test-practice: practice
	python3 -m unittest practice.test_practice

.PHONY: test-atelier
test-atelier: practice
	python3 -m unittest atelier.test_feedback

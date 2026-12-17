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

.PHONY: tuft tuft-cuda test-tuft
tuft: tuft-paint canvas-view
tuft-paint: mobicat-paint.cpp $(wildcard *.h) practice/portrait.patch practice/station.h atelier/session.h $(wildcard tuft/*.h) tuft/physical.patch tuft/build.py
	python3 tuft/build.py
tuft-cuda: tuft
	python3 -m tuft.compile
test-tuft: tuft tuft-parity
	MOBICAT_BACKEND=cpu ./tuft-parity
	python3 -m unittest tuft.test_tuft
tuft-parity: tuft/parity.cpp tuft/device.h tuft/kernel.h
	$(CXX) $(CXXFLAGS) -ffp-contract=off $< -ldl -o $@
.PHONY: test-tuft-cuda
test-tuft-cuda: tuft-cuda tuft-parity
	MOBICAT_BACKEND=cuda ./tuft-parity
	python3 -m tuft.bench build/tuft-test

.PHONY: tuft-film
TUFT_DIR ?= build/tuft
BACKEND ?= cpu
tuft-film: $(if $(filter cuda,$(BACKEND)),tuft-cuda,tuft)
	python3 -m tuft.strokes $(TUFT_DIR) point blue filbert flat --backend $(BACKEND)
	MOBICAT_BACKEND=$(BACKEND) python3 -m tuft.controls $(TUFT_DIR)
	MOBICAT_BACKEND=$(BACKEND) python3 -m tuft.poppies $(TUFT_DIR)
	python3 -m tuft.camera $(TUFT_DIR) filbert-new wide-new blue-old blue-new wet-new point-new flat-new
	python3 -m tuft.audit $(TUFT_DIR)
	python3 -m tuft.movie $(TUFT_DIR) $(TUFT_DIR)/films

tuft-inspect: tuft/inspect.cpp tuft/separation.h tuft/kernel.h
	$(CXX) $(CXXFLAGS) $< -o $@
tuft-probe: tuft-paint tuft/probe.cpp
	python3 tuft/build.py --probe

.PHONY: test-coupling coupling-film
CONTACT_DIR ?= build/tuft-contacts
test-coupling: tuft tuft-probe tuft-inspect
	python3 -m unittest tuft.test_coupling
coupling-film: $(if $(filter cuda,$(BACKEND)),tuft-cuda,tuft) tuft-probe tuft-inspect
	MOBICAT_BACKEND=$(BACKEND) python3 -m tuft.comparison $(CONTACT_DIR) --run --audit --shoot blue wide filbert
	python3 -m tuft.contact_movie $(CONTACT_DIR) $(CONTACT_DIR)/films

.PHONY: studio8 studio8-cuda test-studio8
studio8: tuft studio/libstudio.so
studio/libstudio.so: studio/moving.h studio/coupled.h studio/rods14.h studio/linen.h studio/level.h studio/dense.h studio/volume.h studio/engine.h studio/engine.cpp tuft/kernel.h tuft/device.h
	$(CXX) $(CXXFLAGS) -ffp-contract=off -fPIC -shared -fopenmp studio/engine.cpp -ldl -o $@
studio8-cuda: studio8 tuft-cuda
test-studio8: studio8
	python3 -m unittest studio.test_studio

.PHONY: test-studio8-cuda
test-studio8-cuda: studio8-cuda
	python3 -m studio.device_check

STUDIO_DIR ?= build/studio8
.PHONY: studio8-art studio8-viewer studio8-audit studio8-film
studio8-art: studio8
	python3 -m studio.sunbeam $(STUDIO_DIR)/study --side 2048 --movie 1040
	python3 -m studio.compose $(STUDIO_DIR)/study $(STUDIO_DIR)/study/Honey.json

studio8-viewer: studio8-art
	npm test --prefix studio
	python3 -m studio.bundle $(STUDIO_DIR)/study $(STUDIO_DIR)/Sunbeam.html
	python3 -m studio.verify_view $(STUDIO_DIR)/Sunbeam.html

studio8-audit: studio8-art tuft-inspect
	python3 -m studio.audit $(STUDIO_DIR) $(STUDIO_DIR)/Studio-audit.json --run

studio8-film: studio8-viewer
	@mkdir -p $(STUDIO_DIR)/adaptive
	MOBICAT_COUPLING=adaptive MOBICAT_AUDIT_CONTACTS=1 python3 -m tuft.strokes $(STUDIO_DIR)/adaptive filbert
	python3 -m tuft.camera $(STUDIO_DIR)/adaptive filbert-new
	python3 -m studio.take $(STUDIO_DIR)/Sunbeam.html $(STUDIO_DIR)/robot-frames
	python3 -m studio.movie $(STUDIO_DIR)/robot-frames $(STUDIO_DIR)/adaptive/filbert-new.mp4 $(STUDIO_DIR)/study/Sunbeam.png $(STUDIO_DIR)
	python3 -m studio.grip_film $(STUDIO_DIR)/Sunbeam.html $(STUDIO_DIR)/robot-frames $(STUDIO_DIR)/Robot-Grip.mp4

STUDIO12_DIR ?= build/studio12
.PHONY: test-studio12 test-studio12-cuda studio12-art studio12-film
test-studio12: studio8
	python3 -m unittest studio.test_studio studio.test_salon
	python3 -m studio.bench12 $(STUDIO12_DIR)/cpu.json
test-studio12-cuda: studio8-cuda
	python3 -m studio.bench12 $(STUDIO12_DIR)/device.json --cuda --side 512

studio12-art: studio8
	python3 -m studio.salon $(STUDIO12_DIR) --side 1800 --movie 1080
studio12-film: studio12-art
	npm test --prefix studio
	python3 -m studio.cinema $(STUDIO12_DIR)

.PHONY: studio14
studio14: studio13

.PHONY: studio13
studio13: studio/libstudio.so studio/liblens13.so
studio/liblens13.so: studio/lens13.cpp studio/engine.h studio/coupled.h studio/rods14.h studio/dense.h studio/volume.h tuft/kernel.h
	$(CXX) -O3 -std=c++17 -fPIC -shared -fopenmp $< -o $@

.PHONY: test-paint
test-paint: studio14
	OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 python -m unittest studio.test_sketchbook studio.test_painting studio.test_modeling studio.test_palette studio.test_atelier studio.field.test_field studio.test_features studio.test_workflow studio.test_routing studio.reel15.room.test_room studio.test_studio14 studio.test_coupled

.PHONY: test-physical
test-physical: studio14
	bash rebuild.sh still --input examples/current.json --strict
	PYTHONPATH=. python -m studio.sketchbook review work-current-wet --box 410 410 560 510
	PYTHONPATH=. python session/test_physical.py work-current-wet/surface

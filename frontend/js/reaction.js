// frontend/js/reaction.js
// Reaction equation animation engine

var Reaction = {
    // ── State ──
    active: false,
    currentTab: 'reactants',
    autoRotate: true,
    autoRotateTimer: null,
    reactantModels: [],
    productModels: [],
    atomMapping: null,
    ghostSpheres: [],

    // ── DOM refs ──
    tabsEl: null,
    tabReactants: null,
    tabProducts: null,

    init: function() {
        console.log('[Reaction] init called');
        this.tabsEl = document.getElementById('reaction-tabs');
        this.tabReactants = document.getElementById('tab-reactants');
        this.tabProducts = document.getElementById('tab-products');

        if (!this.tabsEl) { console.log('[Reaction] tabsEl not found, aborting init'); return; }

        var self = this;
        this.tabReactants.addEventListener('click', function() { self.switchTab('reactants'); });
        this.tabProducts.addEventListener('click', function() { self.switchTab('products'); });
        console.log('[Reaction] init complete');
    },

    reset: function() {
        console.log('[Reaction] reset');
        this.active = false;
        this.currentTab = 'reactants';
        this.reactantModels = [];
        this.productModels = [];
        this.atomMapping = null;
        this.ghostSpheres = [];
        if (this.autoRotateTimer) { clearTimeout(this.autoRotateTimer); this.autoRotateTimer = null; }
        if (this.tabsEl) this.tabsEl.classList.remove('visible');
    },

    // ── Load reaction_3d data ──
    loadMolecules: function(molecules) {
        console.log('[Reaction] loadMolecules called with', molecules.length, 'molecules');
        this.reset();
        this.active = true;

        for (var i = 0; i < molecules.length; i++) {
            var m = molecules[i];
            console.log('[Reaction] molecule', i, ':', m.role, m.name, 'mol_block len:', m.mol_block ? m.mol_block.length : 0);
            if (m.role === 'reactant') {
                this.reactantModels.push(m);
            } else {
                this.productModels.push(m);
            }
        }

        console.log('[Reaction] loaded', this.reactantModels.length, 'reactants,', this.productModels.length, 'products');
        this.renderTab('reactants');
        if (this.tabsEl) { this.tabsEl.classList.add('visible'); console.log('[Reaction] tabs shown'); }
    },

    // ── Tab switching ──
    switchTab: function(tab) {
        console.log('[Reaction] switchTab to', tab, 'active:', this.active);
        if (!this.active) return;
        this.currentTab = tab;
        this.stopAutoRotate();

        if (tab === 'reactants') {
            this.tabReactants.classList.add('active');
            this.tabProducts.classList.remove('active');
        } else {
            this.tabProducts.classList.add('active');
            this.tabReactants.classList.remove('active');
        }

        this.renderTab(tab);
    },

    renderTab: function(tab) {
        console.log('[Reaction] renderTab', tab, 'viewer:', !!viewer);
        if (!viewer) return;

        var models = tab === 'reactants' ? this.reactantModels : this.productModels;
        console.log('[Reaction] rendering', models.length, 'models for', tab);

        viewer.removeAllModels();
        viewer.removeAllLabels();

        for (var i = 0; i < models.length; i++) {
            var mb = models[i].mol_block;
            console.log('[Reaction] addModel', i, 'for', tab, 'block len:', mb ? mb.length : 'NULL');
            viewer.addModel(mb, 'sdf');
        }

        viewer.setStyle({}, buildStyleConfig(currentStyle || 'ball-stick'));
        if (typeof showLabels !== 'undefined' && showLabels) addAtomLabels();
        viewer.zoomTo();
        viewer.render();
        if (typeof updateLegend === 'function') updateLegend();

        this.showGhostAtoms(tab);
    },

    // ── Ghost atoms for atom mapping ──
    showGhostAtoms: function(tab) {
        console.log('[Reaction] showGhostAtoms', tab, 'mapping:', !!this.atomMapping, 'viewer:', !!viewer);
        this.clearGhostSpheres();
        if (!this.atomMapping || !viewer) { console.log('[Reaction] showGhostAtoms early return'); return; }

        var atoms;
        var color;
        if (tab === 'reactants') {
            atoms = this.atomMapping.leaving_atoms || [];
            color = '0xff6b6b';  // red = leaving
        } else {
            atoms = this.atomMapping.arriving_atoms || [];
            color = '0x4ade80';  // green = arriving
        }
        console.log('[Reaction] adding', atoms.length, 'ghost spheres for', tab, 'color:', color);

        for (var i = 0; i < atoms.length; i++) {
            var a = atoms[i];
            console.log('[Reaction] ghost sphere', i, 'at', a.pos, 'label:', a.label);
            viewer.addSphere({
                center: {x: a.pos[0], y: a.pos[1], z: a.pos[2]},
                radius: 0.45,
                color: color,
                opacity: 0.75,
            });
        }
        viewer.render();
        console.log('[Reaction] ghost spheres rendered');
    },

    clearGhostSpheres: function() {
        if (viewer) {
            try { viewer.removeAllShapes(); } catch(e) {}
        }
        this.ghostSpheres = [];
    },

    // ── Play atom morphing animation ──
    playAnimation: function() {
        console.log('[Reaction] playAnimation called - active:', this.active, 'mapping:', !!this.atomMapping, 'viewer:', !!viewer);
        if (!this.active || !this.atomMapping || !viewer) { console.log('[Reaction] playAnimation early return'); return; }
        var self = this;

        var leaving = this.atomMapping.leaving_atoms || [];
        var arriving = this.atomMapping.arriving_atoms || [];

        console.log('[Reaction] leaving:', leaving.length, 'arriving:', arriving.length);
        if (leaving.length === 0 && arriving.length === 0) { console.log('[Reaction] no atoms to animate'); return; }

        // Ensure on reactant tab
        this.switchTab('reactants');
        this.showGhostAtoms('reactants');
        console.log('[Reaction] phase 1: red ghosts on reactants, will switch to products in 2s');

        setTimeout(function() {
            console.log('[Reaction] phase 2: switching to products');
            self.clearGhostSpheres();
            self.switchTab('products');
            self.showGhostAtoms('products');

            // Clear highlights after 1.5s
            setTimeout(function() {
                console.log('[Reaction] phase 3: clearing all ghosts');
                self.clearGhostSpheres();
                viewer.render();
            }, 1500);
        }, 2000);
    },

    // ── Auto-rotate between tabs on first load ──
    startAutoRotate: function() {
        console.log('[Reaction] startAutoRotate - active:', this.active, 'mapping:', !!this.atomMapping);
        if (!this.active) { console.log('[Reaction] startAutoRotate early return (not active)'); return; }
        var self = this;
        this.stopAutoRotate();
        this.switchTab('reactants');

        console.log('[Reaction] auto-rotate timer set for 3s');
        this.autoRotateTimer = setTimeout(function() {
            console.log('[Reaction] auto-rotate timer fired, atomMapping:', !!self.atomMapping);
            if (self.atomMapping) {
                console.log('[Reaction] has atomMapping, calling playAnimation');
                self.playAnimation();
            } else {
                console.log('[Reaction] no atomMapping, switching to products tab');
                self.switchTab('products');
            }
        }, 3000);
    },

    stopAutoRotate: function() {
        if (this.autoRotateTimer) {
            clearTimeout(this.autoRotateTimer);
            this.autoRotateTimer = null;
        }
        this.autoRotate = false;
    },
};

// Initialize on DOM ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() { Reaction.init(); });
} else {
    Reaction.init();
}

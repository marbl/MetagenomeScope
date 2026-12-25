/* Certain operations (like calling cy.fit() to fit the display to everything
 * in the graph) are not accessible through Dash-Cytoscape's interface, at
 * least as of writing.
 *
 * We can work around this by extracting the existing Cytoscape.js instance
 * after-the-fact and then using it to do stuff. There appears to be no
 * official, well-documented way to do this, but the secret evil way of
 * doing this is accessing the _cyreg.cy attribute of the DOM element
 * containing the Cytoscape.js instance (which we've given the ID "cy" in
 * main.py). This workaround is from https://stackoverflow.com/a/52603597.
 *
 * I am hesitant to rely on such a silly hack for this, but it appears that
 * this has remained unbroken for 7+ years now -- and it looks like lots of
 * other Dash-Cytoscape projects use this same workaround, judging by
 * https://github.com/search?q=_cyreg.cy+dash&type=code
 *
 * So I guess we can keep this workaround for now. In the future, if this
 * suddenly breaks, maybe we can just rip out Dash-Cytoscape entirely in
 * favor of handling all of the Cytoscape.js stuff ourself in clientside
 * callbacks / etc. Or we can access the underlying cy instance in a
 * different way (e.g.
 * https://github.com/plotly/dash-cytoscape/issues/187#issuecomment-1924583683
 * which I don't really understand -- where is the "cy" variable coming from
 * there?).
 */
function getCy() {
    return document.getElementById("cy")._cyreg.cy;
}

/* Extracts data from e.g. a collection of selected nodes in Cytoscape.js. */
function getCyCollectionData(collection) {
    let objData = [];
    for (let i = 0; i < collection.length; i++) {
        let o = collection[i];
        objData.push(o.data());
    }
    return objData;
}

/* If an edge is tagged as a badLine that Cytoscape.js refuses to draw, then
 * remove the .withctrlpts class -- which should change it back to a regular
 * "bezier"-style edge.
 */
function rescueEdges(edges, edgeLabels) {
    let rescuedIDs = [];
    let rct = 0;
    edges.forEach(function (e) {
        if (e._private.rscratch.badLine) {
            // If an edge is marked as bad but doesn't have the withctrlpts
            // class, this probably indicates that the user both selected the
            // edge and a node adjacent to it. In this case, the question of
            // which rescuing callback is triggered first is arbitrary, right?
            // Both callbacks would go through the relevant edges, and the
            // first callback would rescue edges as needed and the second
            // would just see the already-rescued edge and be like dang that's
            // crazy. It looks like there is some delay between when we fix
            // the edge and when Cytoscape.js restores the badLine attribute?
            // (Or maybe the Dash callbacks just fire too quickly together
            // or something.)
            //
            // I guess this could also indicate e.g. that the user has moved
            // stuff around in a way that breaks the edge display, e.g.
            // smushing a node into another node or something. In that case
            // (and really in either case) there is nothing more we can do
            // here -- things should already be okay.
            if (e.hasClass("withctrlpts")) {
                e.removeClass("withctrlpts");
                rescuedIDs.push(e.data("id"));
                rct++;
            }
        }
    });
    if (rct > 0) {
        console.log(
            "Of the",
            edges.length,
            edgeLabels,
            "-- detected and rescued",
            rct,
            "bad edge(s):",
        );
        console.log(rescuedIDs.join("\n"));
    }
}

/* In rare cases, Cytoscape.js can make an edge get routed off into the
 * middle of nowhere and back. I don't know why this happens, but we can
 * at least detect these cases and flatten them.
 *
 * See https://github.com/marbl/MetagenomeScope/issues/406.
 */
function fixGoofyEdges(cy) {
    let nodeBB = cy.nodes().boundingBox();
    // This could maybe be tweaked more
    let TOL = 10000;
    let rescuedIDs = [];
    let rct = 0;
    cy.edges().forEach(function (e) {
        if (
            e._private.bodyBounds.x1 < nodeBB.x1 - TOL ||
            e._private.bodyBounds.x2 > nodeBB.x2 + TOL ||
            e._private.bodyBounds.y1 < nodeBB.y1 - TOL ||
            e._private.bodyBounds.y2 > nodeBB.y2 + TOL
        ) {
            e.removeClass("withctrlpts");
            rescuedIDs.push(e.data("id"));
            rct++;
        }
    });
    if (rct > 0) {
        console.log(
            "Detected and rescued",
            rct,
            "goofy edge(s) that left the bounding box (see #406 on GitHub):",
        );
        console.log(rescuedIDs.join("\n"));
    }
}

function tryToSetBadEdgeDragRescuer(cy) {
    // this only needs to be set once
    const SET_FLAG = "_mgscBindingsSet";
    if (!cy.data(SET_FLAG)) {
        // so far it does not look like this is a bottleneck, but we could
        // rate limit this if desired (or e.g. only do stuff when dragging
        // is done)
        cy.on("drag", "node", function (evt) {
            let node = evt.target;
            rescueEdges(
                node.connectedEdges(),
                "adjacent edge(s) to dragged node(s)",
            );
        });
        cy.data(SET_FLAG, true);
    }
}

var LAST_TIME_DRAW_BUTTON_CLICKED = null;

function getCurrTime() {
    let d = new Date();
    return {
        dobj: d,
        dstr: d.toLocaleString() + " " + d.getMilliseconds() + "ms"
    };
}

function logDrawTime() {
    t = getCurrTime();
    LAST_TIME_DRAW_BUTTON_CLICKED = t.dobj;
    console.log("Draw button click at", t.dstr);
}

function logRenderTime() {
    t = getCurrTime();
    // purposefully trying to align the log text here to make comparison easier
    console.log("Cyjs render event at", t.dstr);
    if (LAST_TIME_DRAW_BUTTON_CLICKED !== null) {
        duration_sec = (t.dobj - LAST_TIME_DRAW_BUTTON_CLICKED) / 1000;
        console.log("Time since last draw button click:", duration_sec, "sec");
    }
}

function initTooltips() {
    // Initialize all tooltips: from
    // https://getbootstrap.com/docs/5.3/components/tooltips/#enable-tooltips
    const tooltipTriggerList = document.querySelectorAll(
        '[data-bs-toggle="tooltip"]'
    );
    const tooltipList = [...tooltipTriggerList].map(
        tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl)
    );
}

const WIPE_DONE_FLAG = "_mgscWipeDone";
const FIT_PADDING_PX = 20;

/* For more information about clientside callbacks, see
 * https://dash.plotly.com/clientside-callbacks -- this next line
 * (window.dash_clientside...) is based on their docs.
 */
window.dash_clientside = Object.assign({}, window.dash_clientside, {
    toasts: {
        showNewToast: function (toasts) {
            /* It looks like Bootstrap requires us to use JS to show the toast. If we
             * try to show it ourselves (by just adding the "show" class when creating
             * the toast) then the toast never goes away and also doesn't have smooth
             * animation when appearing. As far as I can tell, using a clientside
             * callback (https://dash.plotly.com/clientside-callbacks) is the smoothest
             * way to do this.
             *
             * (The "data-mgsc-shown" attribute makes sure that we don't re-show a toast
             * that has already been shown. This is because one of the draw() callback's
             * outputs is the toastHolder's children, so even if we just draw the graph
             * successfully without triggering any new toasts then this clientside
             * callback will still be triggered. Oh no! "data-mgsc-shown" fixes things.)
             */
            var tele = document.getElementById("toastHolder").lastChild;
            if (
                tele !== null &&
                tele.getAttribute("data-mgsc-shown") === "false"
            ) {
                var toast = bootstrap.Toast.getOrCreateInstance(tele);
                toast.show();
                tele.setAttribute("data-mgsc-shown", "true");
            }
        },
    },
    cyManip: {
        init: function (onPageLoad, stylesheet) {
            let cy = cytoscape({
                container: document.getElementById("cy"),
                style: stylesheet,
                maxZoom: 9,
                boxSelectionEnabled: true,
            });
            // Cytoscape.js triggers a unique event for each selected node.
            // You'd think that we should then just append the selected node
            // to a list of "currently selected nodes" that triggers a Dash
            // callback, right? Unfortunately!!! this is either impossible or
            // super obscure, because dash_clientside.set_props() exists but
            // dash_clientside.get_props() does not exist.
            //
            // We could then fix THAT by having each event callback go through
            // the full collection of selected nodes (cy.nodes(":selected")),
            // but the problem with THAAAT is that it's inefficient (we would
            // be building up the same silly list of node data O(N^2) times,
            // if the user box-selects a bunch of nodes at once).
            //
            // A nice way around this is *debouncing* the selection events, so
            // that we only build this list of selected node data (and update
            // Dash about this) once per selection event. This is based on the
            // beautiful solution in https://stackoverflow.com/a/16701044, and
            // happens to also match what Dash-Cytoscape is doing under the
            // hood (https://github.com/plotly/dash-cytoscape/blob/f96e760f3b84c3f4d7ecbfaa905e9d57c698456d/src/lib/components/Cytoscape.react.js#L189-L203).

            // both Max Franz' solution & Dash Cytoscape's use 100 ms, but I
            // think using a shorter interval is fine since it makes things
            // snappier (plus, even if this messes up and results in multiple
            // invocations of dash, it won't break anything - it will just be
            // slightly inefficent)
            let DEBOUNCE_TIME_MS = 50;
            let selectionEventTimeout;
            cy.on("select unselect", "node,edge", function (e) {
                clearTimeout(selectionEventTimeout);
                selectionEventTimeout = setTimeout(function () {
                    let ndata = getCyCollectionData(cy.nodes(":selected"));
                    let edata = getCyCollectionData(cy.edges(":selected"));
                    dash_clientside.set_props(
                        "selectedNodeAndPatternJSONFromJS",
                        { data: ndata },
                    );
                    dash_clientside.set_props("selectedEdgeJSONFromJS", {
                        data: edata,
                    });
                }, DEBOUNCE_TIME_MS);
            });
            // The callback below will trigger exactly once, upon (re)drawing
            // the graph. If there's stuff you wanna do to clear the app state
            // when that happens, you can do it here.
            cy.on("remove", "node,edge", function (e) {
                // because we remove everything at once, we will trigger a
                // bunch of "remove" events (one per element in the graph).
                // To avoid unnecessarily doing the same thing a zillion
                // times we could use a timeout (like above), or - since we
                // know this gets done exactly once per draw - we can just
                // use a simple flag
                if (!cy.data(WIPE_DONE_FLAG)) {
                    // prevent the silly race condition where the user selects
                    // stuff, then IMMEDIATELY redraws the graph. Even if this
                    // race condition were to trigger (you can test it by
                    // setting DEBOUNCE_TIME_MS to something big like 3000 aka
                    // 3 sec), it shouldn't cause a problem - because
                    // cy.nodes(":selected"), etc will be empty upon redrawing
                    // the graph. However, let's be careful and prevent this
                    // anyway
                    clearTimeout(selectionEventTimeout);

                    // if stuff is already selected, clear it
                    dash_clientside.set_props(
                        "selectedNodeAndPatternJSONFromJS",
                        { data: [] },
                    );
                    dash_clientside.set_props("selectedEdgeJSONFromJS", {
                        data: [],
                    });
                    cy.data(WIPE_DONE_FLAG, true);
                }
            });
            // Prep some things to make timing drawing easier
            document.getElementById("drawButton").addEventListener("click", logDrawTime);
            cy.on("render", logRenderTime);
            // Not really Cytoscape.js related, but initialize the Bootstrap
            // tooltips used throughout the application. We do this here, in a
            // callback, so that this is done after the UI has been created
            initTooltips();
        },
        changeEles: function (eles, layoutSettings) {
            let cy = getCy();
            // TODO: is there a more performant way to wipe everything? I mean
            // we COULD just call cy.destroy() but that is not recommended per
            // https://js.cytoscape.org/#performance/optimisations
            cy.remove(cy.elements());
            cy.data(WIPE_DONE_FLAG, false);
            cy.add(eles);
            // If we used a Graphviz layout program to lay out the graph, then
            // this will just change the layout name to "preset". However, if
            // we are using a client-side layout algorithm like Dagre, then
            // this will actually do the work of running that layout algorithm
            // here.
            cy.layout(layoutSettings).run();
            // NOTE: both fixGoofyEdges() and rescueEdges() involve iterating
            // through all of the edges in the graph. If this somehow becomes
            // a bottleneck then we can combine them into just one loop
            fixGoofyEdges(cy);
            rescueEdges(cy.edges(), "edge(s) on initial draw");
            // This isn't its own function because of a Dash bug? with multiple
            // clientside callbacks with the same input and no outputs -
            // https://github.com/plotly/dash/issues/3596
            tryToSetBadEdgeDragRescuer(cy);
            cy.fit(FIT_PADDING_PX);
        },
        changeStylesheet: function (stylesheet) {
            let cy = getCy();
            cy.style(stylesheet);
            // Since changing the stylesheet can now mean adding or removing a
            // border on selected nodes, let's rescue adjacent bad edges to any
            // nodes that were selected while we changed the stylesheet.
            // Test case: node 37 in the Flye yeast DOT file. If you select it
            // (so that it is darkened) and then apply the option to use
            // borders on selected nodes while it is selected, then the edges
            // adjacent to this node (in particular the green 37 -> 40 edge)
            // should be rescued if necessary.
            //
            // We use cy.one() so that this is only done once after each time
            // we change the stylesheet -- no need to run this scan for every
            // element whose style gets changed or anything.
            //
            // (And I guess let's listen to both node and edge styles. I doubt
            // adjusting edge thickness will cause bad edges in most cases but
            // may as well be safe.)
            //
            // Note that, if we just run this code immediately after calling
            // cy.style() without using an event listener like cy.one(), then
            // this code is run BEFORE edges actually turn bad -- we need to
            // wait for the stylesheet update to finish, hence why we listen to
            // the "style" event. It's a bit unclear but it seems based on
            // https://stackoverflow.com/a/48044752, etc. that cy.style() does
            // not work synchronously.
            let scope = this;
            cy.one("style", "node,edge", function (e) {
                let selectedNodes = cy.nodes(":selected");
                if (selectedNodes.length > 0) {
                    scope.rescueAdjacentBadEdges(
                        getCyCollectionData(selectedNodes),
                    );
                }
            });
        },
        rescueAdjacentBadEdges: function (selectedNodes) {
            if (selectedNodes.length > 0) {
                let cy = getCy();
                let adjEdges = cy.collection();
                for (let i = 0; i < selectedNodes.length; i++) {
                    let n = selectedNodes[i];
                    adjEdges.merge(cy.getElementById(n.id).connectedEdges());
                }
                rescueEdges(adjEdges, "adjacent edge(s) to selected node(s)");
            }
        },
        rescueSelectedBadEdges: function (selectedEdges) {
            if (selectedEdges.length > 0) {
                let cy = getCy();
                let selEdges = cy.collection();
                for (let i = 0; i < selectedEdges.length; i++) {
                    selEdges.merge(cy.getElementById(selectedEdges[i].id));
                }
                rescueEdges(selEdges, "selected edge(s)");
            }
        },
        fit: function (nClicks) {
            let cy = getCy();
            cy.fit(FIT_PADDING_PX);
        },
        fitToSelected: function (nClicks) {
            let cy = getCy();
            // NOTE: in older versions of metagenomescope, we maintained a list of
            // selected nodes/edges/patterns using cy.on('select'), etc. This let us
            // avoid having to search through everything drawn in the graph when fitting
            // to all selected elements. I may do this eventually but for now it is
            // sufficient to just search through the graph in this callback.
            cy.fit(cy.$(":selected"), FIT_PADDING_PX);
        },
        takeScreenshot: function (request) {
            let cy = getCy();
            // NOTE: the first way I tried to implement this involved just
            // determining the screenshot function based on the image type.
            // so, "png" --> cy.png(), "jpg" --> cy.jpg(), etc.
            // This resulted in bizarre errors of the form
            // 'can't access property "_private", this is undefined'.
            //
            // IT TURNS OUT THAT this is because when you pass functions around
            // in JS the meaning of the "this" keyword can get messed up --
            // see https://stackoverflow.com/a/59060545.
            //
            // You apparently can sort of solve this by replacing e.g.
            // "f = cy.png;" with "f = cy.png.bind(cy);", but that's hideous,
            // isn't it?
            //
            // So ........ let's just call each function separately to avoid
            // these nightmares
            let content;
            let fnSuffix;
            let isBase64 = true;
            if (request.imageType === "png") {
                content = cy.png(request.options);
                fnSuffix = "png";
            } else if (request.imageType === "jpg") {
                content = cy.jpg(request.options);
                fnSuffix = "jpg";
            } else if (request.imageType === "svg") {
                content = cy.svg(request.options);
                fnSuffix = "svg";
                isBase64 = false;
            } else {
                alert("bad screenshot request image type - see console");
                console.log(request);
                return;
            }
            if (isBase64) {
                // slice off the "data:image/png:base64," prefix, which
                // dcc.Download does not expect -
                // https://stackoverflow.com/a/40289667
                content = content.split(",")[1];
            }
            return {
                filename: request.filename + "." + fnSuffix,
                content: content,
                base64: isBase64,
            };
        },
    },
    selection: {
        /* Selects and zooms to a list of node names.
         *
         * @param {Object} nodeSelectionInfo contains information from the
         *     "nodeSelectionInfo" dcc.Store in the dash application. Basically
         *     this should contain two entries: (1) "requestGood" (maps to a
         *     bool) and (2) "nodesToSelect" (maps to an array of node IDs).
         *
         * If requestGood maps to a falsy value, then this will just log that
         * we caught a bad search request and not do anything.
         *
         * Otherwise, this will unselect all currently-selected nodes in the
         * Cytoscape.js graph, select all nodes in the array of nodesToSelect,
         * and zoom to them in the graph.
         *
         * Note that node names in nodeToSelect should match up exactly with
         * the labels of currently drawn nodes in the graph (e.g. "40-L"
         * instead of "40").
         */
        showSelectedNodes: function (nodeSelectionInfo) {
            if (!nodeSelectionInfo["requestGood"]) {
                console.log("Caught a bad search request.");
            } else {
                let cy = getCy();
                let eles = cy.collection();
                for (
                    var i = 0;
                    i < nodeSelectionInfo["nodesToSelect"].length;
                    i++
                ) {
                    let nid = nodeSelectionInfo["nodesToSelect"][i];
                    let newEle = cy.getElementById(nid);
                    if (newEle.empty()) {
                        // I think we could show a toast here but that will
                        // take some finagling
                        alert(
                            "Node with ID " +
                                nid +
                                " not currently " +
                                "drawn? Should never happen by this point.",
                        );
                        return;
                    }
                    eles.merge(newEle);
                }
                cy.fit(eles, FIT_PADDING_PX);
                cy.$(":selected").unselect();
                eles.select();
            }
        },
        showSelectedPath: function (pathSelectionInfo) {
            if (!pathSelectionInfo["requestGood"]) {
                console.log("Caught a bad path selection request.");
            } else {
                let cy = getCy();
                let eles = cy.collection();
                for (var i = 0; i < pathSelectionInfo["eles"].length; i++) {
                    let name = pathSelectionInfo["eles"][i];
                    if (pathSelectionInfo["nodes"]) {
                        newEles = cy.nodes(
                            '[label="' +
                                name +
                                '"], ' +
                                '[label="' +
                                name +
                                '-L"], ' +
                                '[label="' +
                                name +
                                '-R"]',
                        );
                    } else {
                        newEles = cy.edges('[edgeID="' + name + '"]');
                    }
                    if (newEles.empty()) {
                        // Can happen if the user clicks on a path during
                        // drawing; see
                        // https://github.com/marbl/MetagenomeScope/issues/473.
                        // Ideally we'd block these clicks entirely, but this
                        // is fine for now
                        alert(
                            "Can't show selected path: element with name " +
                                name +
                                " not currently drawn."
                        );
                        return;
                    }
                    eles.merge(newEles);
                }
                // The key term "zoom" is set in ui_config.py as
                // PATH_SETTINGS_ZOOM.
                // I don't like duplicating it here, but... I mean, that's the
                // easiest way to do this.
                // I guess we COULD define some mechanism for passing
                // config variables from py -> js but whatever
                if (pathSelectionInfo["path_settings"].indexOf("zoom") >= 0) {
                    cy.fit(eles, FIT_PADDING_PX);
                }
                cy.$(":selected").unselect();
                eles.select();
            }
        },
    },
});

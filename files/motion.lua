-- Lumen · Load after config.animations. Game mode owns animations:enabled.
return function()
    local file = io and io.open and io.open(os.getenv("HOME") .. "/.config/lumen/motion", "r")
    local mode = file and file:read("*l") or "cinema"
    if file then file:close() end
    local quick, reduced = mode == "quick", mode == "reduced"

    hl.curve("lumen_focus", {type="bezier", points={{0.14,0.84},{0.23,1.04}}})
    hl.curve("lumen_track", {type="bezier", points={{0.19,0.74},{0.16,1}}})
    hl.curve("lumen_exit",  {type="bezier", points={{0.36,0.02},{0.83,0.42}}})

    local function animate(leaf, cinemaSpeed, quickSpeed, curve, style, allowReduced)
        hl.animation({
            leaf = leaf, enabled = not reduced or allowReduced == true,
            speed = reduced and 0.8 or (quick and quickSpeed or cinemaSpeed),
            bezier = reduced and "linear" or curve, style = style,
        })
    end

    -- Move both workspace edges in lockstep. Hyprland selects the direction.
    animate("workspaces",   3.8, 1.8, "lumen_track", "slide")
    animate("windows",      2.8, 1.6, "lumen_track")
    animate("windowsMove",  2.6, 1.5, "lumen_track")
    animate("windowsIn",    3.2, 1.7, "lumen_focus", quick and "popin 96%" or "popin 86%")
    animate("windowsOut",   1.5, 1.0, "lumen_exit",  quick and "popin 98%" or "popin 93%")
    animate("layersIn",     2.9, 1.5, "lumen_track", "slide")
    animate("layersOut",    1.6, 1.0, "lumen_exit", "slide")

    -- Short dissolves and focus colour remain available without movement.
    animate("fade",         1.8, 1.1, "lumen_track", nil, true)
    animate("fadeOut",      1.5, 1.0, "lumen_exit", nil, true)
    animate("fadeLayersIn", 1.6, 1.0, "lumen_track", nil, true)
    animate("fadeLayersOut",1.4, 0.9, "lumen_exit", nil, true)
    animate("border",       2.4, 1.1, "lumen_track", nil, true)
end

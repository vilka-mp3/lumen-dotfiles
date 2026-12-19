-- Load last so Noctalia's generated templates remain untouched.
local path=os.getenv("HOME").."/.local/share/lumen/"
local command='"$HOME/.local/bin/lumen" '
hl.config({misc={disable_hyprland_logo=true,disable_splash_rendering=true,background_color="rgb(07070a)"}})
dofile(path.."motion.lua")()
dofile(path.."frame.lua")()
hl.bind("SUPER + SHIFT + code:31",hl.dsp.exec_cmd(command.."studio"),{description="Lumen · Обои и эффекты"})
hl.bind("SUPER + ALT + code:25",hl.dsp.exec_cmd(command.."next"),{description="Lumen · Следующий кадр"})
hl.bind("SUPER + ALT + SHIFT + code:25",hl.dsp.exec_cmd(command.."prev"),{description="Lumen · Предыдущий кадр"})
hl.layer_rule({name="lumen-film",match={namespace="^lumen-(welcome|transition|studio)$"},no_anim=true})
hl.layer_rule({name="lumen-bar",match={namespace="^waybar$"},blur=true,ignore_alpha=.2})
hl.on("hyprland.start",function()
    hl.exec_cmd(command.."login")
end)

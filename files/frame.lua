return function()
    local f=io.open(os.getenv("HOME").."/.cache/lumen/colors.json","r")
    if not f then return end
    local text=f:read("*a")
    f:close()
    local function get(n,default)
        return text:match('"'..n..'"%s*:%s*"#(%x%x%x%x%x%x)"') or default
    end
    local a,b,s=get('accent','ff7894'),get('alt','eeafbd'),get('panel','211f25')
    hl.config({general={gaps_in=4,gaps_out=8,border_size=2,
        col={active_border={colors={"rgb("..a..")","rgb("..b..")"},angle=44},inactive_border="rgba("..s.."b2)"}},
        decoration={rounding=11,rounding_power=3,shadow={range=23,color="rgba(07060b58)"}}})
end

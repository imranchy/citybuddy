import type { Place, PlaceImage } from "@/types/place";

/**
 * Openly licensed Wikimedia Commons pictures for places without a photo of their own. They show the
 * kind of place, never the place itself, so every use must carry the "example picture" label.
 * They are not stored in the database. Each row: picture, page, author, licence, licence page.
 */
const PICTURES: Record<string, [string, string, string, string, string][]> = {
  restaurant: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/b/be/2021_%E2%80%94_Erste_Julireise_Mateus2019_%E2%80%94_Batch_%28191%29.jpg/960px-2021_%E2%80%94_Erste_Julireise_Mateus2019_%E2%80%94_Batch_%28191%29.jpg", "https://commons.wikimedia.org/wiki/File:2021_%E2%80%94_Erste_Julireise_Mateus2019_%E2%80%94_Batch_(191).jpg", "Mateus2019", "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0"],
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/1/10/2021_%E2%80%94_Erste_Julireise_Mateus2019_%E2%80%94_Batch_%28258%29.jpg/960px-2021_%E2%80%94_Erste_Julireise_Mateus2019_%E2%80%94_Batch_%28258%29.jpg", "https://commons.wikimedia.org/wiki/File:2021_%E2%80%94_Erste_Julireise_Mateus2019_%E2%80%94_Batch_(258).jpg", "Mateus2019", "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0"],
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3f/%28Pasta%29_by_David_Adam_Kess_%28pic.2%29.jpg/960px-%28Pasta%29_by_David_Adam_Kess_%28pic.2%29.jpg", "https://commons.wikimedia.org/wiki/File:(Pasta)_by_David_Adam_Kess_(pic.2).jpg", "David Adam Kess", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  tram_stop: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d8/Tram_in_Turin_Torino_%281%29.jpg/960px-Tram_in_Turin_Torino_%281%29.jpg", "https://commons.wikimedia.org/wiki/File:Tram_in_Turin_Torino_(1).jpg", "MOs810", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e6/Tram_in_Turin_Torino_%286%29.jpg/960px-Tram_in_Turin_Torino_%286%29.jpg", "https://commons.wikimedia.org/wiki/File:Tram_in_Turin_Torino_(6).jpg", "MOs810", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f8/Torino%2C_tram%2C_2022_%284%29.jpg/960px-Torino%2C_tram%2C_2022_%284%29.jpg", "https://commons.wikimedia.org/wiki/File:Torino,_tram,_2022_(4).jpg", "MOs810", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  supermarket: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5a/20140909-0251_Costa_Mesa_Mitsuwa.JPG/960px-20140909-0251_Costa_Mesa_Mitsuwa.JPG", "https://commons.wikimedia.org/wiki/File:20140909-0251_Costa_Mesa_Mitsuwa.JPG", "Nandaro", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/0/0f/2010_07_12790_6366_Chenggong_Supermarkets_in_Taiwan_Highway_11_Taiwan.JPG/960px-2010_07_12790_6366_Chenggong_Supermarkets_in_Taiwan_Highway_11_Taiwan.JPG", "https://commons.wikimedia.org/wiki/File:2010_07_12790_6366_Chenggong_Supermarkets_in_Taiwan_Highway_11_Taiwan.JPG", "Lord Koxinga", "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0"],
  ],
  cafe: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a8/Bicerin.jpg/960px-Bicerin.jpg", "https://commons.wikimedia.org/wiki/File:Bicerin.jpg", "Jeremy hunsinger", "CC BY 2.0", "https://creativecommons.org/licenses/by/2.0"],
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/8/80/02025_0005_Sweet_amuse-bouche.jpg/960px-02025_0005_Sweet_amuse-bouche.jpg", "https://commons.wikimedia.org/wiki/File:02025_0005_Sweet_amuse-bouche.jpg", "Marsilar", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/c/ce/Barista_serves_a_cup_of_coffee_with_heart-shaped_foam_in_a_cafe_setting.jpg/960px-Barista_serves_a_cup_of_coffee_with_heart-shaped_foam_in_a_cafe_setting.jpg", "https://commons.wikimedia.org/wiki/File:Barista_serves_a_cup_of_coffee_with_heart-shaped_foam_in_a_cafe_setting.jpg", "Shixart1985", "CC BY 2.0", "https://creativecommons.org/licenses/by/2.0"],
  ],
  fast_food: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/1/15/Acre_Pizza_-_December_2024_-_Sarah_Stierch_02.jpg/960px-Acre_Pizza_-_December_2024_-_Sarah_Stierch_02.jpg", "https://commons.wikimedia.org/wiki/File:Acre_Pizza_-_December_2024_-_Sarah_Stierch_02.jpg", "Missvain", "CC0", "http://creativecommons.org/publicdomain/zero/1.0/deed.en"],
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/2/27/Cassone.jpg/960px-Cassone.jpg", "https://commons.wikimedia.org/wiki/File:Cassone.jpg", "Łukasz Pojezierski", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  pharmacy: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1d/Bologna_%2841826869670%29.jpg/960px-Bologna_%2841826869670%29.jpg", "https://commons.wikimedia.org/wiki/File:Bologna_(41826869670).jpg", "Fred Romero from Paris, France", "CC BY 2.0", "https://creativecommons.org/licenses/by/2.0"],
  ],
  pub: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8a/20181204_184125_bar_in_lodz_poland_december_2018.jpg/960px-20181204_184125_bar_in_lodz_poland_december_2018.jpg", "https://commons.wikimedia.org/wiki/File:20181204_184125_bar_in_lodz_poland_december_2018.jpg", "Rakoon", "CC0", "http://creativecommons.org/publicdomain/zero/1.0/deed.en"],
  ],
  bakery: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b8/%28Artisan_bread%29_pic.a05.JPG/960px-%28Artisan_bread%29_pic.a05.JPG", "https://commons.wikimedia.org/wiki/File:(Artisan_bread)_pic.a05.JPG", "David Adam Kess", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  bar: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5e/Aperol_Spritz_-_July_2024_-_Sarah_Stierch.jpg/960px-Aperol_Spritz_-_July_2024_-_Sarah_Stierch.jpg", "https://commons.wikimedia.org/wiki/File:Aperol_Spritz_-_July_2024_-_Sarah_Stierch.jpg", "Missvain", "CC0", "http://creativecommons.org/publicdomain/zero/1.0/deed.en"],
  ],
  hotel: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/6/67/1._Travunija.jpg/960px-1._Travunija.jpg", "https://commons.wikimedia.org/wiki/File:1._Travunija.jpg", "Humsko", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  ice_cream: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/3/32/2019-09-21_16_28_10_Chocolate_gelato_from_The_Chocolatorium_along_Old_Mill_Road_in_the_East_Arlington_section_of_Arlington%2C_Bennington_County%2C_Vermont.jpg/960px-2019-09-21_16_28_10_Chocolate_gelato_from_The_Chocolatorium_along_Old_Mill_Road_in_the_East_Arlington_section_of_Arlington%2C_Bennington_County%2C_Vermont.jpg", "https://commons.wikimedia.org/wiki/File:2019-09-21_16_28_10_Chocolate_gelato_from_The_Chocolatorium_along_Old_Mill_Road_in_the_East_Arlington_section_of_Arlington,_Bennington_County,_Vermont.jpg", "Famartin", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/5/57/2019-09-21_16_27_55_Mint_chocolate_chip_gelato_from_The_Chocolatorium_along_Old_Mill_Road_in_the_East_Arlington_section_of_Arlington%2C_Bennington_County%2C_Vermont.jpg/960px-thumbnail.jpg", "https://commons.wikimedia.org/wiki/File:2019-09-21_16_27_55_Mint_chocolate_chip_gelato_from_The_Chocolatorium_along_Old_Mill_Road_in_the_East_Arlington_section_of_Arlington,_Bennington_County,_Vermont.jpg", "Famartin", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  local_specialty_shop: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/8/87/Bologna_da_mangiare_formaggi_e_salumi_in_via_drapperie.jpg/960px-Bologna_da_mangiare_formaggi_e_salumi_in_via_drapperie.jpg", "https://commons.wikimedia.org/wiki/File:Bologna_da_mangiare_formaggi_e_salumi_in_via_drapperie.jpg", "magalibobois from ITALIA", "CC BY 2.0", "https://creativecommons.org/licenses/by/2.0"],
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b9/Gianduiotti.jpg/960px-Gianduiotti.jpg", "https://commons.wikimedia.org/wiki/File:Gianduiotti.jpg", "Clop", "Public domain", ""],
  ],
  market: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1e/Vegetables_%2816678842090%29.jpg/960px-Vegetables_%2816678842090%29.jpg", "https://commons.wikimedia.org/wiki/File:Vegetables_(16678842090).jpg", "Moyan Brenn from Italy", "CC BY 2.0", "https://creativecommons.org/licenses/by/2.0"],
  ],
  fitness_centre: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/2/29/FitNationInterior.jpg/960px-FitNationInterior.jpg", "https://commons.wikimedia.org/wiki/File:FitNationInterior.jpg", "Jesse Balay", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  sports_centre: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/3/36/AISN_Basketball_Court.jpg/960px-AISN_Basketball_Court.jpg", "https://commons.wikimedia.org/wiki/File:AISN_Basketball_Court.jpg", "Jeffduckett", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  museum: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d7/090_MNACTEC_%28Terrassa%29%2C_exposici%C3%B3_En%C3%A9rgeia%2C_l%27%C3%A8xit_de_les_bombetes_i_els_electrodom%C3%A8stics.jpg/960px-090_MNACTEC_%28Terrassa%29%2C_exposici%C3%B3_En%C3%A9rgeia%2C_l%27%C3%A8xit_de_les_bombetes_i_els_electrodom%C3%A8stics.jpg", "https://commons.wikimedia.org/wiki/File:090_MNACTEC_(Terrassa),_exposici%C3%B3_En%C3%A9rgeia,_l%27%C3%A8xit_de_les_bombetes_i_els_electrodom%C3%A8stics.jpg", "Enric", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  public_toilet: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/2/24/Biennale_Di_Venezia_2007_Toilette.jpg/960px-Biennale_Di_Venezia_2007_Toilette.jpg", "https://commons.wikimedia.org/wiki/File:Biennale_Di_Venezia_2007_Toilette.jpg", "AlMare", "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0"],
  ],
  gallery: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/7/72/2016_beaches_install_with_white.jpg/960px-2016_beaches_install_with_white.jpg", "https://commons.wikimedia.org/wiki/File:2016_beaches_install_with_white.jpg", "Alissaleona", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  guest_house: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d2/At_Sardinia_2024_007.jpg/960px-At_Sardinia_2024_007.jpg", "https://commons.wikimedia.org/wiki/File:At_Sardinia_2024_007.jpg", "Mike Peel", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  community_centre: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/5/59/0X8A2797.jpg/960px-0X8A2797.jpg", "https://commons.wikimedia.org/wiki/File:0X8A2797.jpg", "Divyakantl", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  emergency_service: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/1/15/Commissariato.jpg/960px-Commissariato.jpg", "https://commons.wikimedia.org/wiki/File:Commissariato.jpg", "Angeloarch", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  nightclub: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/9/90/DJ_equipment_set_up_for_a_party_at_a_venue_in_the_evening_with_people_in_the_background_enjoying_the_music.jpg/960px-DJ_equipment_set_up_for_a_party_at_a_venue_in_the_evening_with_people_in_the_background_enjoying_the_music.jpg", "https://commons.wikimedia.org/wiki/File:DJ_equipment_set_up_for_a_party_at_a_venue_in_the_evening_with_people_in_the_background_enjoying_the_music.jpg", "Shixart1985", "CC BY 2.0", "https://creativecommons.org/licenses/by/2.0"],
  ],
  cinema: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a6/109_CINEMAS_MM_Yokohama_07.JPG/960px-109_CINEMAS_MM_Yokohama_07.JPG", "https://commons.wikimedia.org/wiki/File:109_CINEMAS_MM_Yokohama_07.JPG", "Thirteen-fri", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  luggage_storage: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cc/Busan_Central_Bus_Terminal_Locker.jpg/960px-Busan_Central_Bus_Terminal_Locker.jpg", "https://commons.wikimedia.org/wiki/File:Busan_Central_Bus_Terminal_Locker.jpg", "hyolee2", "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0"],
  ],
  playground: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e9/100_0997.JPG/960px-100_0997.JPG", "https://commons.wikimedia.org/wiki/File:100_0997.JPG", "cs1669", "CC BY-SA 3.0", "http://creativecommons.org/licenses/by-sa/3.0/"],
  ],
  theatre: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/7/78/Teatro_Massaia.jpeg/960px-Teatro_Massaia.jpeg", "https://commons.wikimedia.org/wiki/File:Teatro_Massaia.jpeg", "Jackseven77", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  library: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/0/08/American_Library_reading_area.jpg/960px-American_Library_reading_area.jpg", "https://commons.wikimedia.org/wiki/File:American_Library_reading_area.jpg", "Liudmila", "Public domain", ""],
  ],
  hostel: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/9/98/Breakfast_at_Gardiner_House_Hostel.jpg/960px-Breakfast_at_Gardiner_House_Hostel.jpg", "https://commons.wikimedia.org/wiki/File:Breakfast_at_Gardiner_House_Hostel.jpg", "Mx. Granger", "CC0", "http://creativecommons.org/publicdomain/zero/1.0/deed.en"],
  ],
  mosque: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c4/-_panoramio_%281852%29.jpg/960px--_panoramio_%281852%29.jpg", "https://commons.wikimedia.org/wiki/File:-_panoramio_(1852).jpg", "intzar Hussain", "CC BY 3.0", "https://creativecommons.org/licenses/by/3.0"],
  ],
  buddhist_temple: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/c/ca/Buddhist_temple_of_the_Sinhalese_community_in_Ponte_a_Moriano_%28Lucca%2C_Italy%29.jpg/960px-Buddhist_temple_of_the_Sinhalese_community_in_Ponte_a_Moriano_%28Lucca%2C_Italy%29.jpg", "https://commons.wikimedia.org/wiki/File:Buddhist_temple_of_the_Sinhalese_community_in_Ponte_a_Moriano_(Lucca,_Italy).jpg", "Gabriele85", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  historic_site: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cd/Porticos_in_the_courtyard%2C_Palazzo_dell%27Universit%C3%A0%2C_Turin%2C_Italy.jpg/960px-Porticos_in_the_courtyard%2C_Palazzo_dell%27Universit%C3%A0%2C_Turin%2C_Italy.jpg", "https://commons.wikimedia.org/wiki/File:Porticos_in_the_courtyard,_Palazzo_dell%27Universit%C3%A0,_Turin,_Italy.jpg", "Pmk58", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  tourist_information: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8f/2021_%E2%80%94_Erste_Julireise_Mateus2019_%E2%80%94_Batch_%28389%29.jpg/960px-2021_%E2%80%94_Erste_Julireise_Mateus2019_%E2%80%94_Batch_%28389%29.jpg", "https://commons.wikimedia.org/wiki/File:2021_%E2%80%94_Erste_Julireise_Mateus2019_%E2%80%94_Batch_(389).jpg", "Mateus2019", "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0"],
  ],
  church: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/9/91/ChiesaVisitazioneeSanBarnaba-Torino.JPG/960px-ChiesaVisitazioneeSanBarnaba-Torino.JPG", "https://commons.wikimedia.org/wiki/File:ChiesaVisitazioneeSanBarnaba-Torino.JPG", "K.Weise", "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0"],
  ],
  hospital: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/e/ed/2023-01-28_20_31_04_A_corridor_within_the_labor_recovery_ward_at_Capital_Health_Medical_Center_-_Hopewell_in_Hopewell_Township%2C_Mercer_County%2C_New_Jersey.jpg/960px-2023-01-28_20_31_04_A_corridor_within_the_labor_recovery_ward_at_Capital_Health_Medical_Center_-_Hopewell_in_Hopewell_Township%2C_Mercer_County%2C_New_Jersey.jpg", "https://commons.wikimedia.org/wiki/File:2023-01-28_20_31_04_A_corridor_within_the_labor_recovery_ward_at_Capital_Health_Medical_Center_-_Hopewell_in_Hopewell_Township,_Mercer_County,_New_Jersey.jpg", "Famartin", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  shopping_centre: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/8/82/Appia_Antica_shopping_mall.jpg/960px-Appia_Antica_shopping_mall.jpg", "https://commons.wikimedia.org/wiki/File:Appia_Antica_shopping_mall.jpg", "Saggittarius A", "CC BY 4.0", "https://creativecommons.org/licenses/by/4.0"],
  ],
  arts_centre: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/8/82/1%D9%86%DA%AF%D8%A7%D8%B1%D8%AE%D8%A7%D9%86%D9%87_%D8%B7%D9%88%D8%B1.jpg/960px-1%D9%86%DA%AF%D8%A7%D8%B1%D8%AE%D8%A7%D9%86%D9%87_%D8%B7%D9%88%D8%B1.jpg", "https://commons.wikimedia.org/wiki/File:1%D9%86%DA%AF%D8%A7%D8%B1%D8%AE%D8%A7%D9%86%D9%87_%D8%B7%D9%88%D8%B1.jpg", "Hghassami", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  souvenir_shop: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9f/-_panoramio_-_Diego_Viveros_%285%29.jpg/960px--_panoramio_-_Diego_Viveros_%285%29.jpg", "https://commons.wikimedia.org/wiki/File:-_panoramio_-_Diego_Viveros_(5).jpg", "Diego Viveros", "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0"],
  ],
  bus_station: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/2/26/9_Bus_Comazzi_D80_210418.jpg/960px-9_Bus_Comazzi_D80_210418.jpg", "https://commons.wikimedia.org/wiki/File:9_Bus_Comazzi_D80_210418.jpg", "NAC", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0"],
  ],
  bike_sharing: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f6/Berlin_avril_2017_%2871%29.jpg/960px-Berlin_avril_2017_%2871%29.jpg", "https://commons.wikimedia.org/wiki/File:Berlin_avril_2017_(71).jpg", "Benoît Prieur", "CC0", "http://creativecommons.org/publicdomain/zero/1.0/deed.en"],
  ],
  hindu_temple: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/8/81/Damodara_puja2.jpg/960px-Damodara_puja2.jpg", "https://commons.wikimedia.org/wiki/File:Damodara_puja2.jpg", "Dedda71", "CC BY-SA 3.0", "http://creativecommons.org/licenses/by-sa/3.0/"],
  ],
  music_venue: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e7/011_Michael_Porter_Photography_Milltown_Brothers_Kanteena_Lancaster_25.11.23.jpg/960px-011_Michael_Porter_Photography_Milltown_Brothers_Kanteena_Lancaster_25.11.23.jpg", "https://commons.wikimedia.org/wiki/File:011_Michael_Porter_Photography_Milltown_Brothers_Kanteena_Lancaster_25.11.23.jpg", "Michael Porter", "CC BY 3.0", "https://creativecommons.org/licenses/by/3.0"],
  ],
  tourist_apartment: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/8/84/Cuisinette_studio_in_Sherbrooke_April_2010.jpg/960px-Cuisinette_studio_in_Sherbrooke_April_2010.jpg", "https://commons.wikimedia.org/wiki/File:Cuisinette_studio_in_Sherbrooke_April_2010.jpg", "Shadiac", "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0"],
  ],
  railway_station: [
    ["https://thumb.wikimedia.org/wikipedia/commons/thumb/6/66/Binari_Torino_Lingotto.jpg/960px-Binari_Torino_Lingotto.jpg", "https://commons.wikimedia.org/wiki/File:Binari_Torino_Lingotto.jpg", "Incola", "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0"],
  ],
};

/** The same place always gets the same picture. */
export function examplePicture(place: Pick<Place, "id" | "category">): PlaceImage | null {
  const options = PICTURES[place.category];
  if (!options) return null;
  const [url, page, attribution, license, licenseUrl] = options[place.id % options.length];
  return {
    source: "example", image_url: url, thumbnail_url: url, source_page_url: page, attribution, license, license_url: licenseUrl || null,
  };
}

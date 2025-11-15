/*
 Завдання на SQL до лекції 03.
 */


/*
1.
Вивести кількість фільмів в кожній категорії.
Результат відсортувати за спаданням.
*/
-- SQL code goes here...

select count (R.film_id ), c."name"    from film_category r
join category c  on r.category_id = c.category_id  
group by r.category_id, c."name"  order by count (R.film_id ) desc

/*
2.
Вивести 10 акторів, чиї фільми брали на прокат найбільше.
Результат відсортувати за спаданням.
*/
-- SQL code goes here...
select count(distinct(r.rental_id )), a.first_name , a.last_name, a.actor_id     from rental r 
join inventory i  on r.inventory_id  = i.inventory_id 
join film f on f.film_id  = i.film_id  
join film_actor fa  on fa.film_id = f.film_id 
join actor a on a.actor_id  = fa.actor_id 
group by  a.last_name  , a.first_name, a.actor_id 
order by  count(distinct(r.rental_id )) desc
limit 10 


/*
3.
Вивести категорія фільмів, на яку було витрачено найбільше грошей
в прокаті
*/
-- SQL code goes here...

select sum(p.amount ), c."name"  from payment p
join rental r  on r.rental_id = p.rental_id 
join inventory i  on i.inventory_id  = r.inventory_id 
join film f  on f.film_id = i.film_id 
join film_category fc  on fc.film_id  = f.film_id 
join category c  on c.category_id = fc.category_id 
group by c."name" order by sum(p.amount ) desc limit 1



/*
4.
Вивести назви фільмів, яких не має в inventory.
Запит має бути без оператора IN
*/
-- SQL code goes here...

select f.title from film f 
left join inventory i on f.film_id = i.film_id
where i.film_id is null 

/*
5.
Вивести топ 3 актори, які найбільше зʼявлялись в категорії фільмів “Children”.
*/
-- SQL code goes here...

select count(f.film_id ) as films_cnt, fa.actor_id, a.first_name , a.last_name   from film f 
join film_category fc on fc.film_id  = f.film_id 
join category c on c.category_id = fc.category_id 
join film_actor fa on fa.film_id  = f.film_id 
join actor a  on a.actor_id  = fa.actor_id 
where c."name" in ('Children')
group by fa.actor_id, a.first_name , a.last_name  
order by films_cnt desc
limit 1

-- updated for homework PR
